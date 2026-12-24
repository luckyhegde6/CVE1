"""Image and video tools for the local browser API."""

from __future__ import annotations

import base64
import io
import json
import math
import mimetypes
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import ExifTags, Image

from cve1.enhancement import enhance_luminance
from cve1.opencode import OpenCodeClient
from cve1.processing import (
    binary_threshold,
    canny_edges,
    gaussian_blur,
    to_grayscale,
)

MAX_IMAGE_BYTES = 20 * 1024 * 1024
MAX_VIDEO_BYTES = 50 * 1024 * 1024
MAX_VIDEO_FRAMES = 6000
MAX_VIDEO_DURATION_SECONDS = 180
MAX_DIMENSION = 4096
ANALYSIS_FRAME_LIMIT = 16
ADAPTER_FRAME_LIMIT = 16
ADAPTER_TOTAL_TIMEOUT_SECONDS = 60
MAX_BLUR_KERNEL = 99
MAX_TILE_GRID = 32
MAX_CLIP_LIMIT = 100.0
MAX_THRESHOLD = 1000.0
MAX_LOCAL_MODEL_RESPONSE_BYTES = MAX_IMAGE_BYTES * 4 // 3 + 1024 * 1024
IMAGE_FORMATS = {"png": ".png", "jpg": ".jpg", "jpeg": ".jpg", "webp": ".webp"}
VIDEO_FORMATS = {"mp4": (".mp4", "mp4v"), "avi": (".avi", "MJPG")}
IMAGE_BYTE_FORMATS = {
    "PNG": ("image/png", ".png"),
    "JPEG": ("image/jpeg", ".jpg"),
    "WEBP": ("image/webp", ".webp"),
    "BMP": ("image/bmp", ".bmp"),
    "GIF": ("image/gif", ".gif"),
}


class MediaToolError(RuntimeError):
    """Raised when a media operation is unavailable or invalid."""


class ModelServiceUnavailable(MediaToolError):
    """Raised when a true deblur or segmentation adapter is not configured."""


@dataclass(frozen=True)
class ToolMediaResult:
    """Encoded media result returned to the local browser UI."""

    data: bytes
    mime_type: str
    filename: str


class _LoopbackRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Refuse redirects that leave the loopback-only adapter boundary."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _require_loopback_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _require_loopback_url(url: str) -> None:
    parsed = urllib.parse.urlsplit(url)
    if (
        parsed.scheme != "http"
        or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise MediaToolError("Local model service redirect must stay on loopback.")


class LocalModelAdapter:
    """Call a user-configured loopback model service for real pixel outputs."""

    def __init__(self, base_url: str | None, *, timeout: float = 30) -> None:
        self.base_url = base_url.rstrip("/") if base_url else None
        self.timeout = timeout
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("local model service timeout must be positive.")
        if self.base_url:
            try:
                _require_loopback_url(self.base_url)
            except MediaToolError as error:
                raise ValueError(
                    "CVE1_MEDIA_MODEL_URL must be a plain HTTP URL on loopback."
                ) from error
        self._opener = urllib.request.build_opener(_LoopbackRedirectHandler())

    def transform(
        self,
        operation: str,
        data: bytes,
        mime_type: str,
        *,
        options: dict[str, Any] | None = None,
    ) -> ToolMediaResult:
        """Request a deblurred image or segmentation mask from the local adapter."""
        if operation not in {"deblur", "mask"}:
            raise ValueError(f"Unsupported local model operation: {operation}")
        if not self.base_url:
            raise ModelServiceUnavailable(
                f"True {operation} requires a local model service. Set "
                "CVE1_MEDIA_MODEL_URL to its loopback base URL; CVE1 will not "
                "substitute sharpening or a generated illustration."
            )
        request_body = json.dumps(
            {
                "image_base64": base64.b64encode(data).decode("ascii"),
                "mime_type": mime_type,
                "options": options or {},
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/v1/{operation}",
            data=request_body,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
            method="POST",
        )
        try:
            with self._opener.open(request, timeout=self.timeout) as response:
                raw_result = response.read(MAX_LOCAL_MODEL_RESPONSE_BYTES + 1)
                if len(raw_result) > MAX_LOCAL_MODEL_RESPONSE_BYTES:
                    raise MediaToolError(
                        "Local model service response exceeds the output size limit."
                    )
                result = json.loads(raw_result)
        except urllib.error.HTTPError as error:
            detail = error.read(300).decode("utf-8", errors="replace")
            raise MediaToolError(
                f"Local model service returned HTTP {error.code}: {detail}"
            ) from error
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            raise MediaToolError(
                f"Local model service request failed: {error}"
            ) from error
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise MediaToolError(
                "Local model service returned invalid JSON."
            ) from error
        field = "mask_base64" if operation == "mask" else "image_base64"
        try:
            output = base64.b64decode(result[field], validate=True)
            output_mime = result["mime_type"]
        except (KeyError, TypeError, ValueError) as error:
            raise MediaToolError(
                f"Local {operation} service response is missing valid "
                f"{field} or mime_type."
            ) from error
        if not isinstance(output_mime, str):
            raise MediaToolError("Local model service returned an invalid mime_type.")
        if operation == "mask" and output_mime != "image/png":
            raise MediaToolError("Semantic mask adapter must return image/png.")
        if output_mime not in {"image/png", "image/jpeg", "image/webp"}:
            raise MediaToolError(f"Unsupported local model output type: {output_mime}")
        if len(output) > MAX_IMAGE_BYTES:
            raise MediaToolError(
                "Local model image output exceeds the image size limit."
            )
        try:
            output_image = _decode_image(output)
        except ValueError as error:
            raise MediaToolError(
                "Local model service did not return a valid image."
            ) from error
        if (
            operation == "mask"
            and output_image.shape[:2] != _decode_image(data).shape[:2]
        ):
            raise MediaToolError(
                "Semantic mask dimensions must match the input image."
            )
        return ToolMediaResult(
            output, output_mime, f"{operation}{_extension(output_mime)}"
        )


def execute_media_tool(
    request: dict[str, Any],
    *,
    opencode: OpenCodeClient,
    local_models: LocalModelAdapter,
) -> dict[str, Any]:
    """Validate and execute one image/video tool call."""
    media_type = request.get("media_type")
    operation = request.get("operation")
    if media_type not in {"image", "video"}:
        raise ValueError("media_type must be image or video.")
    if not isinstance(operation, str):
        raise ValueError("operation must be a string.")
    name = request.get("filename", "upload")
    if not isinstance(name, str) or Path(name).name != name:
        raise ValueError("filename must be a simple file name.")
    encoded = request.get("content_base64")
    if not isinstance(encoded, str):
        raise ValueError("content_base64 is required.")
    try:
        content = base64.b64decode(encoded, validate=True)
    except ValueError as error:
        raise ValueError("content_base64 is invalid.") from error
    limit = MAX_IMAGE_BYTES if media_type == "image" else MAX_VIDEO_BYTES
    if not content:
        raise ValueError("Uploaded media is empty.")
    if len(content) > limit:
        raise ValueError(f"Uploaded media exceeds {limit} bytes.")
    options = request.get("options", {})
    if not isinstance(options, dict):
        raise ValueError("options must be a JSON object.")
    if operation in {"tagify", "classify", "extract-date"}:
        return _analyze(
            media_type,
            operation,
            name,
            content,
            request,
            options,
            opencode,
        )
    result = (
        _transform_image(operation, name, content, options, local_models)
        if media_type == "image"
        else _transform_video(operation, name, content, options, local_models)
    )
    return {
        "kind": "media",
        "filename": result.filename,
        "mime_type": result.mime_type,
        "content_base64": base64.b64encode(result.data).decode("ascii"),
    }


def _transform_image(
    operation: str,
    filename: str,
    data: bytes,
    options: dict[str, Any],
    local_models: LocalModelAdapter,
) -> ToolMediaResult:
    image = _decode_image(data)
    detected_mime, detected_extension = _image_encoding(data)
    if operation in {"deblur", "mask"}:
        adapter_data, mime = _adapter_image_payload(data, detected_mime)
        return local_models.transform(operation, adapter_data, mime, options=options)
    if operation == "process":
        action = options.get("action", "gray")
        if action == "gray":
            output = to_grayscale(image)
        elif action == "blur":
            output = gaussian_blur(
                image, _positive_int(options, "kernel", 5, maximum=MAX_BLUR_KERNEL)
            )
        elif action == "edges":
            output = canny_edges(
                image,
                _bounded_float(options, "threshold1", 100.0, MAX_THRESHOLD),
                _bounded_float(options, "threshold2", 200.0, MAX_THRESHOLD),
            )
        elif action == "threshold":
            output = binary_threshold(
                image, _bounded_float(options, "value", 127.0, 255.0)
            )
        else:
            raise ValueError("process action must be gray, blur, edges, or threshold.")
    elif operation == "enhance":
        method = options.get("method", "clahe")
        if method not in {"global", "clahe"}:
            raise ValueError("enhance method must be global or clahe.")
        output = enhance_luminance(
            image,
            method=method,
            clip_limit=_bounded_float(
                options, "clip_limit", 2.0, MAX_CLIP_LIMIT, minimum=0.0
            ),
            tile_grid_size=(
                _positive_int(options, "tile_x", 8, maximum=MAX_TILE_GRID),
                _positive_int(options, "tile_y", 8, maximum=MAX_TILE_GRID),
            ),
        )
    elif operation == "resize":
        output = _resize(
            image,
            _positive_int(options, "width", maximum=MAX_DIMENSION),
            _positive_int(options, "height", maximum=MAX_DIMENSION),
            keep_aspect=bool(options.get("keep_aspect", True)),
        )
    elif operation == "convert":
        return _encode_image(image, _image_extension(options.get("format", "png")))
    else:
        raise ValueError(f"Unsupported image operation: {operation}")
    return _encode_image(output, detected_extension)


def _transform_video(
    operation: str,
    filename: str,
    data: bytes,
    options: dict[str, Any],
    local_models: LocalModelAdapter,
) -> ToolMediaResult:
    if operation not in {
        "process",
        "enhance",
        "resize",
        "convert",
        "deblur",
        "mask",
    }:
        raise ValueError(f"Unsupported video operation: {operation}")
    if operation == "convert":
        output_extension, codec = _video_format(options.get("format", "mp4"))
    else:
        output_extension, codec = ".mp4", "mp4v"
    with tempfile.TemporaryDirectory(prefix="cve1-media-") as temp_dir:
        source = Path(temp_dir) / f"input{_source_video_extension(filename)}"
        destination = Path(temp_dir) / f"result{output_extension}"
        source.write_bytes(data)
        capture = cv2.VideoCapture(str(source))
        if not capture.isOpened():
            capture.release()
            raise ValueError("Could not decode uploaded video.")
        frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = float(capture.get(cv2.CAP_PROP_FPS))
        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if frame_count <= 0 or frame_count > MAX_VIDEO_FRAMES:
            capture.release()
            raise ValueError(
                f"Video frame count must be between 1 and {MAX_VIDEO_FRAMES}."
            )
        if not (
            0 < fps <= 120
            and 0 < width <= MAX_DIMENSION
            and 0 < height <= MAX_DIMENSION
        ):
            capture.release()
            raise ValueError("Video dimensions or frame rate exceed supported bounds.")
        if frame_count / fps > MAX_VIDEO_DURATION_SECONDS:
            capture.release()
            raise ValueError(
                f"Video duration cannot exceed {MAX_VIDEO_DURATION_SECONDS} seconds."
            )
        if operation in {"deblur", "mask"} and frame_count > ADAPTER_FRAME_LIMIT:
            capture.release()
            raise ValueError(
                f"Video {operation} is limited to {ADAPTER_FRAME_LIMIT} frames."
            )
        deadline = time.monotonic() + ADAPTER_TOTAL_TIMEOUT_SECONDS
        output_width, output_height = width, height
        if operation == "resize":
            resized = _resize(
                np.zeros((height, width, 3), dtype=np.uint8),
                _positive_int(options, "width"),
                _positive_int(options, "height"),
                keep_aspect=bool(options.get("keep_aspect", True)),
            )
            output_height, output_width = resized.shape[:2]
        writer = cv2.VideoWriter(
            str(destination),
            cv2.VideoWriter_fourcc(*codec),
            fps,
            (output_width, output_height),
            True,
        )
        if not writer.isOpened():
            capture.release()
            writer.release()
            raise MediaToolError(
                f"Could not initialize video encoder for {output_extension}."
            )
        processed = 0
        try:
            while processed < frame_count:
                if time.monotonic() > deadline:
                    raise MediaToolError(
                        "Video operation exceeded its processing time budget."
                    )
                success, frame = capture.read()
                if not success:
                    break
                transformed = _transform_frame(
                    operation, frame, options, local_models, filename
                )
                if transformed.ndim == 2:
                    transformed = cv2.cvtColor(transformed, cv2.COLOR_GRAY2BGR)
                if transformed.shape[:2] != (output_height, output_width):
                    transformed = cv2.resize(transformed, (output_width, output_height))
                writer.write(transformed)
                processed += 1
                if (
                    destination.is_file()
                    and destination.stat().st_size > MAX_VIDEO_BYTES
                ):
                    raise MediaToolError(
                        "Processed video exceeds the video size limit."
                    )
        finally:
            capture.release()
            writer.release()
        if processed == 0 or not destination.is_file():
            raise MediaToolError("Video operation did not produce output frames.")
        if destination.stat().st_size > MAX_VIDEO_BYTES:
            raise MediaToolError("Processed video exceeds the video size limit.")
        output_data = destination.read_bytes()
    mime = "video/x-msvideo" if output_extension == ".avi" else "video/mp4"
    return ToolMediaResult(output_data, mime, f"processed{output_extension}")


def _transform_frame(
    operation: str,
    frame: np.ndarray,
    options: dict[str, Any],
    local_models: LocalModelAdapter,
    filename: str,
) -> np.ndarray:
    if operation == "process":
        action = options.get("action", "gray")
        if action == "gray":
            return to_grayscale(frame)
        if action == "blur":
            return gaussian_blur(
                frame, _positive_int(options, "kernel", 5, maximum=MAX_BLUR_KERNEL)
            )
        if action == "edges":
            return canny_edges(
                frame,
                _bounded_float(options, "threshold1", 100.0, MAX_THRESHOLD),
                _bounded_float(options, "threshold2", 200.0, MAX_THRESHOLD),
            )
        if action == "threshold":
            return binary_threshold(
                frame, _bounded_float(options, "value", 127.0, 255.0)
            )
        raise ValueError("process action must be gray, blur, edges, or threshold.")
    if operation == "enhance":
        method = options.get("method", "clahe")
        if method not in {"global", "clahe"}:
            raise ValueError("enhance method must be global or clahe.")
        return enhance_luminance(
            frame,
            method=method,
            clip_limit=_bounded_float(
                options, "clip_limit", 2.0, MAX_CLIP_LIMIT, minimum=0.0
            ),
            tile_grid_size=(
                _positive_int(options, "tile_x", 8, maximum=MAX_TILE_GRID),
                _positive_int(options, "tile_y", 8, maximum=MAX_TILE_GRID),
            ),
        )
    if operation == "resize":
        return _resize(
            frame,
            _positive_int(options, "width", maximum=MAX_DIMENSION),
            _positive_int(options, "height", maximum=MAX_DIMENSION),
            keep_aspect=bool(options.get("keep_aspect", True)),
        )
    if operation in {"deblur", "mask"}:
        ok, buffer = cv2.imencode(".png", frame)
        if not ok:
            raise MediaToolError(
                "Could not encode a video frame for the model adapter."
            )
        mime = "image/png"
        return _decode_image(
            local_models.transform(
                operation, buffer.tobytes(), mime, options=options
            ).data
        )
    return frame


def _analyze(
    media_type: str,
    operation: str,
    filename: str,
    data: bytes,
    request: dict[str, Any],
    options: dict[str, Any],
    opencode: OpenCodeClient,
) -> dict[str, Any]:
    model = request.get("model")
    if not isinstance(model, str) or not model:
        raise ValueError(f"{operation} requires a model ID.")
    if not isinstance(request.get("allow_paid", False), bool):
        raise ValueError("allow_paid must be a boolean.")
    if request.get("allow_paid") is not True:
        raise ValueError(
            "Hosted media analysis requires explicit allow_paid=True confirmation."
        )
    max_frames = _positive_int(options, "max_frames", 8)
    if max_frames > ANALYSIS_FRAME_LIMIT:
        raise ValueError(f"max_frames cannot exceed {ANALYSIS_FRAME_LIMIT}.")
    prompt = {
        "tagify": (
            "Return only JSON with a 'tags' array of concise visual tags for the "
            "provided media. Do not infer personal identity."
        ),
        "classify": (
            "Return only JSON with 'labels' (array) and 'confidence' (0 to 1) "
            "for the main visible content. Do not infer personal identity."
        ),
        "extract-date": (
            "Inspect the provided media for dates visibly written in the scene. "
            "Return only JSON with 'visible_dates', an array of objects containing "
            "'date_text', 'normalized_date' (ISO 8601 when unambiguous, otherwise "
            "null), and 'evidence'. Do not infer a date from context."
        ),
    }[operation]
    parsed = None
    with tempfile.TemporaryDirectory(prefix="cve1-analysis-") as temp_dir:
        if media_type == "image":
            analysis_data, analysis_name = _analysis_payload(data, filename)
            media_path = Path(temp_dir) / analysis_name
        else:
            analysis_data = data
            media_path = Path(temp_dir) / f"input{_source_video_extension(filename)}"
        media_path.write_bytes(analysis_data)
        if media_type == "image":
            text = opencode.analyze_image(
                model, prompt, media_path, allow_paid=request.get("allow_paid", False)
            )
            metadata_dates = _image_dates(data) if operation == "extract-date" else None
        else:
            text = opencode.analyze_video(
                model,
                prompt,
                media_path,
                max_frames=max_frames,
                allow_paid=request.get("allow_paid", False),
            )
            metadata_dates = (
                _video_dates(media_path) if operation == "extract-date" else None
            )
    if text.startswith("```"):
        lines = text.strip().splitlines()
        text = "\n".join(lines[1:-1]) if len(lines) >= 3 else text
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        parsed = None
    result: dict[str, Any] = {
        "kind": "analysis",
        "operation": operation,
        "text": text,
        "parsed": parsed,
    }
    if operation == "extract-date":
        result["metadata_dates"] = metadata_dates
        result["date_evidence"] = {
            "metadata": metadata_dates,
            "visible_content": parsed,
        }
    return result


def _decode_image(data: bytes) -> np.ndarray:
    try:
        with Image.open(io.BytesIO(data)) as source:
            width, height = source.size
    except (Image.DecompressionBombError, OSError, ValueError) as error:
        raise ValueError("Could not inspect uploaded image.") from error
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        raise ValueError(f"Image dimensions cannot exceed {MAX_DIMENSION} pixels.")
    array = np.frombuffer(data, dtype=np.uint8)
    image = cv2.imdecode(array, cv2.IMREAD_COLOR)
    if image is None:
        raise ValueError("Could not decode uploaded image.")
    return image


def _encode_image(image: np.ndarray, extension: str) -> ToolMediaResult:
    success, buffer = cv2.imencode(extension, image)
    if not success:
        raise MediaToolError(f"Could not encode image as {extension}.")
    if buffer.size > MAX_IMAGE_BYTES:
        raise MediaToolError("Processed image exceeds the image size limit.")
    mime = mimetypes.guess_type(f"image{extension}")[0] or "image/png"
    return ToolMediaResult(buffer.tobytes(), mime, f"processed{extension}")


def _resize(
    image: np.ndarray, width: int, height: int, *, keep_aspect: bool
) -> np.ndarray:
    if (
        isinstance(width, bool)
        or not isinstance(width, int)
        or width <= 0
        or isinstance(height, bool)
        or not isinstance(height, int)
        or height <= 0
    ):
        raise ValueError("width and height must be positive integers.")
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        raise ValueError(f"Resize dimensions cannot exceed {MAX_DIMENSION}.")
    if keep_aspect:
        scale = min(width / image.shape[1], height / image.shape[0])
        width = max(1, round(image.shape[1] * scale))
        height = max(1, round(image.shape[0] * scale))
    return cv2.resize(image, (width, height), interpolation=cv2.INTER_AREA)


def _positive_int(
    options: dict[str, Any],
    name: str,
    default: int | None = None,
    *,
    maximum: int | None = None,
) -> int:
    value = options.get(name, default)
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer.")
    if maximum is not None and value > maximum:
        raise ValueError(f"{name} cannot exceed {maximum}.")
    return value


def _bounded_float(
    options: dict[str, Any],
    name: str,
    default: float,
    maximum: float,
    *,
    minimum: float = 0.0,
) -> float:
    value = options.get(name, default)
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or not minimum <= float(value) <= maximum
    ):
        raise ValueError(f"{name} must be a number between {minimum} and {maximum}.")
    return float(value)


def _image_encoding(data: bytes) -> tuple[str, str]:
    """Inspect actual image bytes instead of trusting the uploaded file name."""
    try:
        with Image.open(io.BytesIO(data)) as image:
            detected = IMAGE_BYTE_FORMATS.get(image.format or "")
    except (Image.DecompressionBombError, OSError, ValueError) as error:
        raise ValueError("Could not inspect uploaded image.") from error
    if detected is None:
        raise ValueError("Unsupported image format; use PNG, JPEG, WebP, BMP, or GIF.")
    return detected


def _transcode_png(data: bytes) -> bytes:
    array = _decode_image(data)
    success, buffer = cv2.imencode(".png", array)
    if not success:
        raise MediaToolError("Could not transcode image to PNG.")
    return buffer.tobytes()


def _adapter_image_payload(data: bytes, mime: str) -> tuple[bytes, str]:
    return (_transcode_png(data), "image/png") if mime == "image/bmp" else (data, mime)


def _analysis_payload(data: bytes, filename: str) -> tuple[bytes, str]:
    """Return bytes and a file name OpenCode's image reader accepts."""
    mime, extension = _image_encoding(data)
    if mime in {"image/png", "image/jpeg", "image/webp", "image/gif"}:
        return data, f"input{extension}"
    return _transcode_png(data), "input.png"


def _image_extension(format_name: object) -> str:
    if not isinstance(format_name, str) or format_name.lower() not in IMAGE_FORMATS:
        raise ValueError("format must be png, jpg, jpeg, or webp.")
    return IMAGE_FORMATS[format_name.lower()]


def _video_format(format_name: object) -> tuple[str, str]:
    if not isinstance(format_name, str) or format_name.lower() not in VIDEO_FORMATS:
        raise ValueError("Video format must be mp4 or avi.")
    return VIDEO_FORMATS[format_name.lower()]


def _source_video_extension(filename: str) -> str:
    suffix = Path(filename).suffix.lower()
    return suffix if suffix in {".mp4", ".avi", ".mov", ".mkv"} else ".mp4"


def _extension(mime_type: str) -> str:
    return {
        "image/png": ".png",
        "image/jpeg": ".jpg",
        "image/webp": ".webp",
    }[mime_type]


def _image_dates(data: bytes) -> dict[str, Any]:
    date_tags = ("DateTimeOriginal", "DateTimeDigitized", "DateTime")
    dates: dict[str, str] = {}
    try:
        with Image.open(io.BytesIO(data)) as image:
            exif = image.getexif()
            tag_names = {value: key for key, value in ExifTags.TAGS.items()}
            for tag in date_tags:
                value = exif.get(tag_names.get(tag, -1))
                if value:
                    dates[tag] = str(value)
            try:
                nested = exif.get_ifd(ExifTags.IFD.Exif)
            except (AttributeError, KeyError, TypeError):
                nested = {}
            exif_tags = {value: key for key, value in ExifTags.TAGS.items()}
            for tag in date_tags[:2]:
                value = nested.get(exif_tags.get(tag, -1))
                if value:
                    dates[tag] = str(value)
    except (OSError, ValueError):
        return {"available": False, "dates": {}, "reason": "No readable EXIF metadata."}
    return {"available": bool(dates), "dates": dates}


def _video_dates(video_path: Path) -> dict[str, Any]:
    ffprobe = shutil.which("ffprobe")
    if ffprobe is None:
        return {
            "available": False,
            "dates": [],
            "reason": "ffprobe is not installed; video metadata dates were not read.",
        }
    command = [
        ffprobe,
        "-v",
        "quiet",
        "-show_entries",
        "format_tags=creation_time:stream_tags=creation_time",
        "-of",
        "json",
        str(video_path),
    ]
    try:
        output = subprocess.run(
            command, capture_output=True, text=True, timeout=5, check=True
        )
        data = json.loads(output.stdout)
    except (
        OSError,
        subprocess.CalledProcessError,
        subprocess.TimeoutExpired,
        UnicodeDecodeError,
        json.JSONDecodeError,
    ) as error:
        return {
            "available": False,
            "dates": [],
            "reason": f"ffprobe could not read video metadata: {type(error).__name__}.",
        }
    dates: list[str] = []
    for key in ("format", "streams"):
        value = data.get(key)
        if key == "format" and isinstance(value, dict):
            tags = value.get("tags")
            if isinstance(tags, dict) and tags.get("creation_time"):
                dates.append(str(tags["creation_time"]))
        elif isinstance(value, list):
            for stream in value:
                tags = stream.get("tags") if isinstance(stream, dict) else None
                if isinstance(tags, dict) and tags.get("creation_time"):
                    dates.append(str(tags["creation_time"]))
    return {"available": bool(dates), "dates": sorted(set(dates))}
