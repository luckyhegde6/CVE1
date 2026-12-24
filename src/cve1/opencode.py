"""Local client for OpenCode Console APIs."""

from __future__ import annotations

import base64
import io
import json
import math
import mimetypes
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image

from cve1.orchestration import OrchestrationHarness, TaskContext

MODEL_LIST_URL = "https://opencode.ai/console/api/v1/models"
INFERENCE_ROOT = "https://opencode.ai/inference"
MAX_IMAGE_BYTES = 20 * 1024 * 1024
MAX_IMAGE_DIMENSION = 4096
MAX_VIDEO_FRAMES = 16
MAX_JSON_RESPONSE_BYTES = 64 * 1024 * 1024
MAX_VIDEO_DOWNLOAD_BYTES = 50 * 1024 * 1024


class _RestrictedRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Refuse redirects that leave the trusted Console or video-result host."""

    def __init__(self, allowed_host: str) -> None:
        self.allowed_host = allowed_host

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parsed = urllib.parse.urlsplit(newurl)
        if (
            parsed.scheme != "https"
            or parsed.hostname != self.allowed_host
            or parsed.username
            or parsed.password
            or parsed.port
        ):
            raise OpenCodeError(
                f"Refusing redirect to an untrusted destination: {parsed.hostname!r}"
            )
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class OpenCodeError(RuntimeError):
    """Raised when an OpenCode API request or response is invalid."""

    def __init__(self, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.retryable = retryable


def _prices(value: object) -> list[float]:
    if isinstance(value, dict):
        return [
            float(item)
            for key, item in value.items()
            if key == "price" and isinstance(item, (int, float))
        ] + [
            price
            for key, item in value.items()
            if key != "price"
            for price in _prices(item)
        ]
    if isinstance(value, list):
        return [price for item in value for price in _prices(item)]
    return []


@dataclass(frozen=True)
class Model:
    """A model and its current Console catalog metadata."""

    provider_id: str
    model_id: str
    name: str
    cost: dict[str, Any]
    modalities: dict[str, Any]
    apis: dict[str, Any]

    @property
    def qualified_id(self) -> str:
        """Return provider/model for unambiguous selection."""
        return f"{self.provider_id}/{self.model_id}"

    @property
    def is_free(self) -> bool:
        """Only consider a model free when its catalog has zero-priced entries."""
        prices = _prices(self.cost)
        return bool(prices) and all(price == 0 for price in prices)

    @property
    def input_modalities(self) -> list[str]:
        values = self.modalities.get("input", [])
        return [value for value in values if isinstance(value, str)]

    @property
    def output_modalities(self) -> list[str]:
        values = self.modalities.get("output", [])
        return [value for value in values if isinstance(value, str)]

    def accepts_images(self) -> bool:
        """Return whether catalog metadata allows image input."""
        return any(
            item == "image" or item.startswith("image/")
            for item in self.input_modalities
        )

    def produces(self, media_type: str) -> bool:
        """Return whether catalog metadata declares the requested output type."""
        return any(
            item == media_type or item.startswith(f"{media_type}/")
            for item in self.output_modalities
        )


class OpenCodeClient:
    """Use OpenCode's hosted Console API from a local Python process."""

    def __init__(
        self,
        api_key: str | None = None,
        *,
        timeout: float = 30,
        output_dir: str | Path = "outputs",
        harness: OrchestrationHarness | None = None,
    ) -> None:
        self.api_key = api_key if api_key is not None else os.getenv("OPENCODE_API_KEY")
        self.timeout = timeout
        self.output_dir = Path(output_dir).expanduser().resolve()
        self.harness = harness
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("timeout must be positive.")
        self._api_opener = urllib.request.build_opener(
            _RestrictedRedirectHandler("opencode.ai")
        )
        self._download_opener = urllib.request.build_opener(
            _RestrictedRedirectHandler("vidgen.x.ai")
        )

    def list_models(
        self, *, free_only: bool = False, accepts_images: bool = False
    ) -> list[Model]:
        """Return models currently available to the authenticated workspace."""
        payload = self._request_json("GET", MODEL_LIST_URL)
        if not isinstance(payload, dict):
            raise OpenCodeError("The Console model list must be a JSON object.")
        models: list[Model] = []
        for provider_key, provider in payload.items():
            if not isinstance(provider, dict) or not isinstance(
                provider.get("models"), dict
            ):
                continue
            provider_id = str(provider.get("id", provider_key))
            for model_key, entry in provider["models"].items():
                if not isinstance(entry, dict):
                    continue
                model_id = entry.get("id", model_key)
                if not isinstance(model_id, str):
                    continue
                model = Model(
                    provider_id=provider_id,
                    model_id=model_id,
                    name=str(entry.get("name", model_id)),
                    cost=entry.get("cost", {})
                    if isinstance(entry.get("cost", {}), dict)
                    else {},
                    modalities=entry.get("modalities", {})
                    if isinstance(entry.get("modalities", {}), dict)
                    else {},
                    apis=entry.get("api", {})
                    if isinstance(entry.get("api", {}), dict)
                    else {},
                )
                if free_only and not model.is_free:
                    continue
                if accepts_images and not model.accepts_images():
                    continue
                models.append(model)
        return sorted(models, key=lambda item: item.qualified_id)

    def find_model(
        self,
        identifier: str,
        *,
        allow_paid: bool = False,
        requires_images: bool = False,
    ) -> Model:
        """Find a fresh catalog entry and enforce cost and modality requirements."""
        matches = [
            model
            for model in self.list_models()
            if identifier in (model.model_id, model.qualified_id)
        ]
        if not matches:
            raise OpenCodeError(f"Model unavailable in Console catalog: {identifier}")
        if len(matches) > 1:
            raise OpenCodeError(
                f"Model ID is ambiguous; use provider/model: {identifier}"
            )
        model = matches[0]
        if not model.is_free and not allow_paid:
            raise OpenCodeError(
                f"{model.qualified_id} is not explicitly marked free; "
                "use --allow-paid to confirm possible charges."
            )
        if requires_images and not model.accepts_images():
            raise OpenCodeError(f"{model.qualified_id} does not accept images.")
        return model

    def generate_text(
        self, identifier: str, prompt: str, *, allow_paid: bool = False
    ) -> str:
        """Send a prompt using the model's declared Console API protocol."""
        if not prompt.strip():
            raise ValueError("prompt must not be empty.")
        model = self.find_model(identifier, allow_paid=allow_paid)
        self._check_free_chat_access(model)
        protocol, api = self._model_api(model)
        body = self._request_body(model, protocol, prompt, [])
        response = self._request_json(
            "POST",
            self._model_url(model, protocol, api),
            body,
            headers=self._protocol_headers(protocol),
        )
        return self._extract_text(response, protocol)

    def analyze_image(
        self,
        identifier: str,
        prompt: str,
        image_path: str | Path,
        *,
        allow_paid: bool = False,
    ) -> str:
        """Send a local image to an image-capable model for analysis."""
        if not prompt.strip():
            raise ValueError("prompt must not be empty.")
        model = self.find_model(
            identifier, allow_paid=allow_paid, requires_images=True
        )
        self._check_free_chat_access(model)
        images = [self._read_image(image_path)]
        protocol, api = self._model_api(model)
        response = self._request_json(
            "POST",
            self._model_url(model, protocol, api),
            self._request_body(model, protocol, prompt, images),
            headers=self._protocol_headers(protocol),
        )
        return self._extract_text(response, protocol)

    def analyze_video(
        self,
        identifier: str,
        prompt: str,
        video_path: str | Path,
        *,
        max_frames: int = 8,
        allow_paid: bool = False,
    ) -> str:
        """Analyze a video by sending a bounded number of local JPEG frames."""
        if not 1 <= max_frames <= MAX_VIDEO_FRAMES:
            raise ValueError(f"max_frames must be between 1 and {MAX_VIDEO_FRAMES}.")
        if not prompt.strip():
            raise ValueError("prompt must not be empty.")
        model = self.find_model(
            identifier, allow_paid=allow_paid, requires_images=True
        )
        self._check_free_chat_access(model)
        frames = self._sample_video(video_path, max_frames=max_frames)
        protocol, api = self._model_api(model)
        response = self._request_json(
            "POST",
            self._model_url(model, protocol, api),
            self._request_body(model, protocol, prompt, frames),
            headers=self._protocol_headers(protocol),
        )
        return self._extract_text(response, protocol)

    def generate_image(
        self,
        identifier: str,
        prompt: str,
        output_path: str | Path,
        *,
        provider: str = "openai",
        allow_paid: bool = False,
    ) -> Path:
        """Generate an image through an explicitly selected native API family."""
        if not prompt.strip():
            raise ValueError("prompt must not be empty.")
        model = self.find_model(identifier, allow_paid=allow_paid)
        if not model.produces("image"):
            raise OpenCodeError(f"{model.qualified_id} does not produce images.")
        provider = provider.lower()
        if provider == "google":
            url = (
                f"{INFERENCE_ROOT}/google/v1beta/models/"
                f"{urllib.parse.quote(model.model_id, safe='')}:generateContent"
            )
            body = {
                "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                "generationConfig": {"responseModalities": ["IMAGE"]},
            }
        else:
            paths = {
                "openai": "/openai/v1/images/generations",
                "xai": "/xai/v1/images/generations",
                "minimax": "/minimax/v1/images/generations",
                "openrouter": "/openrouter/api/v1/images",
            }
            if provider not in paths:
                raise ValueError(
                    "provider must be openai, google, xai, minimax, or openrouter."
                )
            url = f"{INFERENCE_ROOT}{paths[provider]}"
            body = {"model": model.model_id, "prompt": prompt}
            if provider in ("openai", "xai"):
                body["response_format"] = "b64_json"
        response = self._request_json("POST", url, body)
        data, mime_type = self._extract_image(response, provider)
        return self._save_media(output_path, data, mime_type)

    def generate_video(
        self,
        identifier: str,
        prompt: str,
        output_path: str | Path,
        *,
        duration: int = 6,
        resolution: str = "720p",
        aspect_ratio: str = "16:9",
        poll_interval: float = 5,
        max_wait: float = 300,
        allow_paid: bool = False,
    ) -> Path:
        """Create and poll an xAI video job, then save its MP4 result."""
        if not prompt.strip():
            raise ValueError("prompt must not be empty.")
        if (
            duration <= 0
            or not math.isfinite(poll_interval)
            or poll_interval < 0
            or not math.isfinite(max_wait)
            or max_wait <= 0
        ):
            raise ValueError(
                "duration and max_wait must be positive; poll_interval must "
                "be non-negative and all values finite."
            )
        model = self.find_model(identifier, allow_paid=allow_paid)
        if not model.produces("video"):
            raise OpenCodeError(f"{model.qualified_id} does not produce videos.")
        created = self._request_json(
            "POST",
            f"{INFERENCE_ROOT}/xai/v1/videos/generations",
            {
                "model": model.model_id,
                "prompt": prompt,
                "duration": duration,
                "resolution": resolution,
                "aspect_ratio": aspect_ratio,
            },
        )
        request_id = created.get("request_id") if isinstance(created, dict) else None
        if not isinstance(request_id, str) or not request_id:
            raise OpenCodeError("Video create response did not contain request_id.")
        encoded_id = urllib.parse.quote(request_id, safe="")
        poll_url = f"{INFERENCE_ROOT}/xai/v1/videos/{encoded_id}"
        deadline = time.monotonic() + max_wait
        while True:
            status = self._request_json("GET", poll_url)
            if not isinstance(status, dict):
                raise OpenCodeError("Video status response must be a JSON object.")
            state = status.get("status")
            if state == "done":
                video = status.get("video")
                video_url = video.get("url") if isinstance(video, dict) else None
                if not isinstance(video_url, str):
                    raise OpenCodeError("Completed video has no video.url.")
                video_parts = urllib.parse.urlsplit(video_url)
                if (
                    video_parts.scheme != "https"
                    or video_parts.hostname != "vidgen.x.ai"
                    or video_parts.username
                    or video_parts.password
                    or video_parts.port
                ):
                    raise OpenCodeError(
                        "Refusing video download from an unexpected host."
                    )
                data = self._request_bytes(
                    "GET",
                    video_url,
                    authenticated=False,
                    headers={"Accept": "video/mp4"},
                )
                return self._save_media(output_path, data, "video/mp4")
            if state == "failed":
                details = status.get("error")
                message = (
                    details.get("message", "provider failed the video job")
                    if isinstance(details, dict)
                    else "provider failed the video job"
                )
                raise OpenCodeError(f"Video generation failed: {message}")
            if state not in ("queued", "pending", "running", "processing"):
                raise OpenCodeError(f"Unknown video job status: {state!r}")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise OpenCodeError(f"Timed out waiting for video job {request_id}.")
            time.sleep(min(poll_interval, remaining))

    def _api_key(self) -> str:
        if not self.api_key:
            raise OpenCodeError("Set OPENCODE_API_KEY before using the Console API.")
        return self.api_key

    @staticmethod
    def _check_free_chat_access(model: Model) -> None:
        if model.provider_id == "opencode" and model.is_free:
            raise OpenCodeError(
                "OpenCode free-tier chat models can only be used from within "
                "OpenCode; external clients receive HTTP 403. Use `opencode run "
                f"-m opencode/{model.model_id} ...` or choose a "
                "paid/connected-provider "
                "model for this Python client."
            )

    def _request_json(
        self,
        method: str,
        url: str,
        body: dict[str, Any] | None = None,
        *,
        headers: dict[str, str] | None = None,
    ) -> Any:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        raw = self._request_bytes(method, url, data, headers=headers)
        try:
            return json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise OpenCodeError(f"OpenCode returned invalid JSON: {error}") from error

    def _request_bytes(
        self,
        method: str,
        url: str,
        data: bytes | None = None,
        *,
        headers: dict[str, str] | None = None,
        authenticated: bool = True,
    ) -> bytes:
        def send() -> bytes:
            return self._request_bytes_once(
                method,
                url,
                data,
                headers=headers,
                authenticated=authenticated,
            )

        if self.harness is None or self.harness.in_worker():
            return send()
        path = urllib.parse.urlsplit(url).path
        if "/console/api/v1/models" in path:
            service = "opencode-model-catalog"
        elif "/videos/" in path:
            service = "opencode-video"
        else:
            service = "opencode-inference"
        return self.harness.run(
            service,
            send,
            retry_safe=method.upper() in {"GET", "HEAD"},
            context=TaskContext(),
        )

    def _request_bytes_once(
        self,
        method: str,
        url: str,
        data: bytes | None = None,
        *,
        headers: dict[str, str] | None = None,
        authenticated: bool = True,
    ) -> bytes:
        request_headers = {"Accept": "application/json"}
        if data is not None:
            request_headers["Content-Type"] = "application/json"
        request_headers.update(headers or {})
        if authenticated:
            request_headers["Authorization"] = f"Bearer {self._api_key()}"
        request = urllib.request.Request(
            url, data=data, headers=request_headers, method=method
        )
        limit = (
            MAX_VIDEO_DOWNLOAD_BYTES
            if not authenticated
            else MAX_JSON_RESPONSE_BYTES
        )
        opener = self._download_opener if not authenticated else self._api_opener
        try:
            with opener.open(request, timeout=self.timeout) as response:
                data = response.read(limit + 1)
            if len(data) > limit:
                raise OpenCodeError(
                    f"OpenCode response exceeds the {limit}-byte limit."
                )
            return data
        except urllib.error.HTTPError as error:
            details = error.read().decode("utf-8", errors="replace")
            raise OpenCodeError(
                f"OpenCode request failed with HTTP {error.code}: {details[:500]}",
                retryable=error.code == 429 or 500 <= error.code <= 599,
            ) from error
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            raise OpenCodeError(
                f"OpenCode request failed: {error}", retryable=True
            ) from error

    @staticmethod
    def _model_api(model: Model) -> tuple[str, dict[str, Any]]:
        for protocol in (
            "chat-completions",
            "messages",
            "responses",
            "generate-content",
        ):
            api = model.apis.get(protocol)
            if isinstance(api, dict) and isinstance(api.get("base_url"), str):
                return protocol, api
        raise OpenCodeError(f"{model.qualified_id} has no supported API protocol.")

    @staticmethod
    def _model_url(model: Model, protocol: str, api: dict[str, Any]) -> str:
        base_url = api["base_url"]
        parsed = urllib.parse.urlsplit(base_url)
        if (
            parsed.scheme != "https"
            or parsed.hostname != "opencode.ai"
            or parsed.username
            or parsed.password
            or parsed.port
            or not parsed.path.startswith("/inference/")
            or parsed.query
            or parsed.fragment
        ):
            raise OpenCodeError(f"Unexpected model API base URL: {base_url}")
        suffix = {
            "chat-completions": "/chat/completions",
            "messages": "/messages",
            "responses": "/responses",
            "generate-content": (
                f"/models/{urllib.parse.quote(model.model_id, safe='')}:generateContent"
            ),
        }[protocol]
        return f"{base_url.rstrip('/')}{suffix}"

    @staticmethod
    def _protocol_headers(protocol: str) -> dict[str, str]:
        if protocol == "messages":
            return {"anthropic-version": "2023-06-01"}
        return {}

    @staticmethod
    def _request_body(
        model: Model,
        protocol: str,
        prompt: str,
        images: list[tuple[str, bytes]],
    ) -> dict[str, Any]:
        if protocol == "chat-completions":
            content: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
            content.extend(
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{mime};base64,{base64.b64encode(data).decode()}"
                    },
                }
                for mime, data in images
            )
            return {
                "model": model.model_id,
                "messages": [{"role": "user", "content": content}],
            }
        if protocol == "messages":
            content = [{"type": "text", "text": prompt}]
            content.extend(
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": mime,
                        "data": base64.b64encode(data).decode(),
                    },
                }
                for mime, data in images
            )
            return {
                "model": model.model_id,
                "max_tokens": 1024,
                "messages": [{"role": "user", "content": content}],
            }
        if protocol == "responses":
            content = [{"type": "input_text", "text": prompt}]
            content.extend(
                {
                    "type": "input_image",
                    "image_url": (
                        f"data:{mime};base64,{base64.b64encode(data).decode()}"
                    ),
                }
                for mime, data in images
            )
            return {
                "model": model.model_id,
                "input": [{"role": "user", "content": content}],
            }
        if protocol == "generate-content":
            parts: list[dict[str, Any]] = [{"text": prompt}]
            parts.extend(
                {
                    "inlineData": {
                        "mimeType": mime,
                        "data": base64.b64encode(data).decode(),
                    }
                }
                for mime, data in images
            )
            return {
                "contents": [{"role": "user", "parts": parts}],
                "generationConfig": {"responseModalities": ["TEXT"]},
            }
        raise OpenCodeError(f"Unsupported model protocol: {protocol}")

    @staticmethod
    def _extract_text(response: Any, protocol: str) -> str:
        try:
            if protocol == "chat-completions":
                text = response["choices"][0]["message"].get("content")
                if text is None:
                    return ""
                if isinstance(text, str):
                    return text
                if isinstance(text, list):
                    return "".join(
                        part.get("text", "")
                        for part in text
                        if isinstance(part, dict) and isinstance(part.get("text"), str)
                    )
            elif protocol == "messages":
                return "".join(
                    part.get("text", "")
                    for part in response["content"]
                    if isinstance(part, dict) and isinstance(part.get("text"), str)
                )
            elif protocol == "responses":
                return "".join(
                    part.get("text", "")
                    for item in response["output"]
                    if isinstance(item, dict)
                    for part in item.get("content", [])
                    if isinstance(part, dict) and isinstance(part.get("text"), str)
                )
            elif protocol == "generate-content":
                return "".join(
                    part.get("text", "")
                    for candidate in response["candidates"]
                    for part in candidate["content"]["parts"]
                    if isinstance(part, dict) and isinstance(part.get("text"), str)
                )
        except (KeyError, IndexError, TypeError) as error:
            raise OpenCodeError(
                "Model response did not contain text output."
            ) from error
        raise OpenCodeError("Model response did not contain text output.")

    @staticmethod
    def _read_image(path: str | Path) -> tuple[str, bytes]:
        image_path = Path(path).expanduser()
        if not image_path.is_file():
            raise FileNotFoundError(f"Input image does not exist: {image_path}")
        mime_type, _ = mimetypes.guess_type(image_path.name)
        if mime_type not in ("image/jpeg", "image/png", "image/webp", "image/gif"):
            raise ValueError(f"Unsupported image file type: {image_path.suffix}")
        data = image_path.read_bytes()
        if not data:
            raise ValueError(f"Input image is empty: {image_path}")
        if len(data) > MAX_IMAGE_BYTES:
            raise ValueError(f"Image exceeds the {MAX_IMAGE_BYTES}-byte limit.")
        try:
            with Image.open(io.BytesIO(data)) as image:
                width, height = image.size
        except (Image.DecompressionBombError, OSError, ValueError) as error:
            raise ValueError(f"Could not inspect input image: {image_path}") from error
        if width > MAX_IMAGE_DIMENSION or height > MAX_IMAGE_DIMENSION:
            raise ValueError(
                f"Image dimensions cannot exceed {MAX_IMAGE_DIMENSION} pixels."
            )
        return mime_type, data

    @staticmethod
    def _sample_video(
        path: str | Path, *, max_frames: int
    ) -> list[tuple[str, bytes]]:
        video_path = Path(path).expanduser()
        if not video_path.is_file():
            raise FileNotFoundError(f"Input video does not exist: {video_path}")
        capture = cv2.VideoCapture(str(video_path))
        if not capture.isOpened():
            capture.release()
            raise ValueError(f"Could not open video: {video_path}")
        frames: list[tuple[str, bytes]] = []
        total_bytes = 0
        try:
            frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
            if frame_count <= 0:
                raise ValueError(f"Video contains no readable frames: {video_path}")
            indices = np.linspace(
                0, frame_count - 1, num=min(max_frames, frame_count), dtype=int
            )
            for index in np.unique(indices):
                capture.set(cv2.CAP_PROP_POS_FRAMES, int(index))
                success, frame = capture.read()
                if not success:
                    continue
                height, width = frame.shape[:2]
                if max(height, width) > MAX_IMAGE_DIMENSION:
                    scale = MAX_IMAGE_DIMENSION / max(height, width)
                    frame = cv2.resize(
                        frame,
                        (max(1, round(width * scale)), max(1, round(height * scale))),
                        interpolation=cv2.INTER_AREA,
                    )
                encoded, buffer = cv2.imencode(
                    ".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 85]
                )
                if encoded:
                    total_bytes += len(buffer)
                    if len(buffer) > MAX_IMAGE_BYTES or total_bytes > MAX_IMAGE_BYTES:
                        raise ValueError(
                            "Sampled video frames exceed the 20 MiB image input "
                            "limit; trim or downscale the video."
                        )
                    frames.append(("image/jpeg", buffer.tobytes()))
        finally:
            capture.release()
        if not frames:
            raise ValueError(f"Could not decode frames from video: {video_path}")
        return frames

    @staticmethod
    def _extract_image(response: Any, provider: str) -> tuple[bytes, str]:
        try:
            if provider == "google":
                parts = response["candidates"][0]["content"]["parts"]
                for part in parts:
                    inline = part.get("inlineData") if isinstance(part, dict) else None
                    if isinstance(inline, dict) and isinstance(inline.get("data"), str):
                        encoded = inline["data"]
                        mime = str(inline.get("mimeType", "image/png"))
                        return base64.b64decode(encoded, validate=True), mime
            else:
                item = response["data"][0]
                encoded = item.get("b64_json") or item.get("data")
                mime = str(item.get("mime_type", item.get("media_type", "image/png")))
                if isinstance(encoded, str):
                    return base64.b64decode(encoded, validate=True), mime
        except (KeyError, IndexError, TypeError, ValueError) as error:
            raise OpenCodeError(
                "Image response has no valid base64 image data."
            ) from error
        raise OpenCodeError("Image response has no supported image bytes.")

    def _save_media(self, path: str | Path, data: bytes, mime_type: str) -> Path:
        extensions = {
            "image/png": ".png",
            "image/jpeg": ".jpg",
            "image/webp": ".webp",
            "video/mp4": ".mp4",
        }
        extension = extensions.get(mime_type)
        if extension is None:
            raise OpenCodeError(f"Unsupported generated media type: {mime_type}")
        output = Path(path).expanduser()
        if not output.is_absolute():
            if output.parts and output.parts[0] == self.output_dir.name:
                output = Path.cwd() / output
            else:
                output = self.output_dir / output
        destination = output.resolve()
        if not destination.is_relative_to(self.output_dir):
            raise ValueError(f"Generated media must be saved under {self.output_dir}.")
        accepted = {extension}
        if extension == ".jpg":
            accepted.add(".jpeg")
        if destination.suffix.lower() not in accepted:
            raise ValueError(f"Output extension must match media type ({extension}).")
        destination.parent.mkdir(parents=True, exist_ok=True)
        try:
            with destination.open("xb") as file:
                file.write(data)
        except FileExistsError as error:
            raise ValueError(
                f"Refusing to overwrite existing output: {destination}"
            ) from error
        return destination
