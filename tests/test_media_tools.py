"""Offline tests for local media operations and adapter boundaries."""

import base64
import io
from pathlib import Path

import cv2
import numpy as np
import pytest
from PIL import Image

from cve1.media_tools import (
    LocalModelAdapter,
    MediaToolError,
    ModelServiceUnavailable,
    _decode_image,
    _image_dates,
    _resize,
    _video_dates,
    execute_media_tool,
)


class NoOpenCode:
    def analyze_image(self, *args, **kwargs):
        raise AssertionError("analysis is not expected")


def png_image() -> bytes:
    image = np.zeros((20, 30, 3), dtype=np.uint8)
    image[4:16, 5:25] = (0, 80, 200)
    success, buffer = cv2.imencode(".png", image)
    assert success
    return buffer.tobytes()


def tool_request(data: bytes, operation: str, **kwargs):
    return {
        "media_type": "image",
        "operation": operation,
        "filename": "sample.png",
        "content_base64": base64.b64encode(data).decode("ascii"),
        **kwargs,
    }


def test_local_resize_returns_scaled_image_and_keeps_source_unchanged():
    source = png_image()
    result = execute_media_tool(
        tool_request(
            source,
            "resize",
            options={"width": 12, "height": 12, "keep_aspect": True},
        ),
        opencode=NoOpenCode(),
        local_models=LocalModelAdapter(None),
    )

    output = cv2.imdecode(
        np.frombuffer(base64.b64decode(result["content_base64"]), np.uint8),
        cv2.IMREAD_COLOR,
    )
    assert output.shape == (8, 12, 3)
    assert source == png_image()


def test_image_processing_and_conversion_use_output_format():
    source = png_image()
    result = execute_media_tool(
        tool_request(source, "process", options={"action": "edges"}),
        opencode=NoOpenCode(),
        local_models=LocalModelAdapter(None),
    )
    assert result["mime_type"] == "image/png"
    output = cv2.imdecode(
        np.frombuffer(base64.b64decode(result["content_base64"]), np.uint8),
        cv2.IMREAD_GRAYSCALE,
    )
    assert output.shape == (20, 30)

    converted = execute_media_tool(
        tool_request(source, "convert", options={"format": "jpg"}),
        opencode=NoOpenCode(),
        local_models=LocalModelAdapter(None),
    )
    assert converted["mime_type"] == "image/jpeg"
    assert converted["filename"].endswith(".jpg")


@pytest.mark.parametrize("operation", ["deblur", "mask"])
def test_true_ai_pixel_tools_fail_when_adapter_is_not_configured(operation):
    with pytest.raises(ModelServiceUnavailable, match="local model service"):
        execute_media_tool(
            tool_request(png_image(), operation),
            opencode=NoOpenCode(),
            local_models=LocalModelAdapter(None),
        )


def test_local_model_service_rejects_non_loopback_urls():
    with pytest.raises(ValueError, match="loopback"):
        LocalModelAdapter("http://192.0.2.10:8080")
    with pytest.raises(ValueError, match="loopback"):
        LocalModelAdapter("https://127.0.0.1:8080")
    with pytest.raises(ValueError, match="timeout"):
        LocalModelAdapter(None, timeout=float("inf"))


def test_image_exif_date_and_missing_ffprobe_are_explicit(monkeypatch):
    image = Image.new("RGB", (3, 3))
    exif = image.getexif()
    exif[306] = "2026:12:23 10:20:30"
    stream = io.BytesIO()
    image.save(stream, format="JPEG", exif=exif)

    dates = _image_dates(stream.getvalue())
    assert dates["available"] is True
    assert dates["dates"]["DateTime"] == "2026:12:23 10:20:30"

    monkeypatch.setattr("cve1.media_tools.shutil.which", lambda _: None)
    missing = _video_dates(Path("sample.mp4"))
    assert missing["available"] is False
    assert "ffprobe is not installed" in missing["reason"]


def test_resize_validates_dimensions_and_aspect_ratio():
    image = np.zeros((20, 40, 3), dtype=np.uint8)
    result = _resize(image, 10, 10, keep_aspect=True)
    assert result.shape[:2] == (5, 10)
    with pytest.raises(ValueError, match="positive integer"):
        _resize(image, 0, 10, keep_aspect=False)


def test_decode_rejects_oversized_dimensions_before_opencv_decode():
    image = Image.new("RGB", (4097, 1))
    stream = io.BytesIO()
    image.save(stream, format="PNG")

    with pytest.raises(ValueError, match="dimensions"):
        _decode_image(stream.getvalue())


@pytest.mark.parametrize(
    ("operation", "options"),
    [
        ("process", {"action": "blur", "kernel": 999999999}),
        ("process", {"action": "threshold", "value": 100000}),
        ("enhance", {"method": "clahe", "tile_x": 999999, "clip_limit": 1e9}),
    ],
)
def test_unbounded_numeric_options_are_rejected(operation, options):
    with pytest.raises(ValueError, match="cannot exceed|must be a number"):
        execute_media_tool(
            tool_request(png_image(), operation, options=options),
            opencode=NoOpenCode(),
            local_models=LocalModelAdapter(None),
        )


def test_adapter_mime_is_inferred_from_image_bytes(monkeypatch):
    seen = {}

    class FakeAdapter:
        def transform(self, operation, data, mime_type, *, options=None):
            seen["mime"] = mime_type
            from cve1.media_tools import ToolMediaResult

            return ToolMediaResult(data, mime_type, "processed.png")

    data = png_image()
    result = execute_media_tool(
        {
            "media_type": "image",
            "operation": "deblur",
            "filename": "misleading.jpg",
            "content_base64": base64.b64encode(data).decode("ascii"),
        },
        opencode=NoOpenCode(),
        local_models=FakeAdapter(),
    )
    assert seen["mime"] == "image/png"
    assert result["kind"] == "media"


def test_adapter_refuses_redirects_to_non_loopback_host():
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread

    class RedirectHandler(BaseHTTPRequestHandler):
        def do_POST(self):
            self.send_response(302)
            self.send_header("Location", "http://example.invalid/secret")
            self.end_headers()

        def log_message(self, *args):
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), RedirectHandler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        from cve1.media_tools import _require_loopback_url

        with pytest.raises(MediaToolError, match="redirect"):
            _require_loopback_url("http://example.invalid/secret")
        adapter = LocalModelAdapter(f"http://127.0.0.1:{server.server_port}")
        with pytest.raises(MediaToolError, match="redirect|request failed"):
            adapter.transform("deblur", png_image(), "image/png")
    finally:
        server.shutdown()
        server.server_close()
