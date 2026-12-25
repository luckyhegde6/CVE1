"""Offline tests using representative OpenCode API response samples."""

import base64
import io
import json
import urllib.error
from pathlib import Path

import pytest
from PIL import Image

from cve1.cli import build_parser
from cve1.opencode import (
    MAX_JSON_RESPONSE_BYTES,
    OpenCodeClient,
    OpenCodeError,
    _RestrictedRedirectHandler,
)

FIXTURES = Path(__file__).parent / "fixtures"


def sample(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def client(tmp_path: Path) -> OpenCodeClient:
    return OpenCodeClient("test-key", output_dir=tmp_path)


def test_client_rejects_unbounded_timeout(tmp_path):
    with pytest.raises(ValueError, match="timeout"):
        OpenCodeClient("test-key", output_dir=tmp_path, timeout=float("inf"))


def test_image_reader_rejects_oversized_dimensions_before_decode(tmp_path):
    image_path = tmp_path / "oversized.png"
    Image.new("RGB", (4097, 1)).save(image_path)

    with pytest.raises(ValueError, match="dimensions"):
        OpenCodeClient._read_image(image_path)


def use_sample_catalog(monkeypatch, instance: OpenCodeClient) -> None:
    original = instance._request_json

    def request(method, url, body=None, *, headers=None):
        if method == "GET" and url.endswith("/console/api/v1/models"):
            return sample("opencode_models.json")
        return original(method, url, body, headers=headers)

    monkeypatch.setattr(instance, "_request_json", request)


def test_model_list_filters_using_live_cost_and_modalities(monkeypatch, tmp_path):
    instance = client(tmp_path)
    monkeypatch.setattr(
        instance,
        "_request_json",
        lambda *args, **kwargs: sample("opencode_models.json"),
    )

    free = instance.list_models(free_only=True)
    visions = instance.list_models(accepts_images=True)

    assert [model.model_id for model in free] == ["sample-free-vision"]
    assert [model.model_id for model in visions] == [
        "sample-free-vision",
        "sample-paid-vision",
    ]


def test_model_selection_requires_explicit_free_price(monkeypatch, tmp_path):
    instance = client(tmp_path)
    monkeypatch.setattr(
        instance,
        "_request_json",
        lambda *args, **kwargs: sample("opencode_models.json"),
    )

    with pytest.raises(OpenCodeError, match="not explicitly marked free"):
        instance.find_model("sample-unknown-price")
    with pytest.raises(OpenCodeError, match="not explicitly marked free"):
        instance.find_model("sample-paid-text")
    assert instance.find_model("sample-paid-text", allow_paid=True).model_id == (
        "sample-paid-text"
    )


def test_text_request_uses_catalog_protocol_and_response_sample(monkeypatch, tmp_path):
    instance = client(tmp_path)
    use_sample_catalog(monkeypatch, instance)

    def post(method, url, body=None, *, headers=None):
        if method == "GET" and url.endswith("/console/api/v1/models"):
            return sample("opencode_models.json")
        assert method == "POST"
        assert url == "https://opencode.ai/inference/openai/v1/chat/completions"
        assert body["model"] == "sample-paid-vision"
        assert body["messages"][0]["content"][0]["text"] == "Describe this"
        return sample("chat_completion.json")

    monkeypatch.setattr(instance, "_request_json", post)
    assert instance.generate_text(
        "sample-paid-vision", "Describe this", allow_paid=True
    ) == (
        "Sample response."
    )


def test_free_chat_models_report_opencode_cli_limitation(monkeypatch, tmp_path):
    instance = client(tmp_path)
    use_sample_catalog(monkeypatch, instance)

    with pytest.raises(OpenCodeError, match="only be used from within OpenCode"):
        instance.generate_text("sample-free-vision", "Hello")


def test_connected_provider_uses_console_connection_route(monkeypatch, tmp_path):
    instance = client(tmp_path)
    use_sample_catalog(monkeypatch, instance)

    def post(method, url, body=None, *, headers=None):
        if method == "GET" and url.endswith("/console/api/v1/models"):
            return sample("opencode_models.json")
        assert url == (
            "https://opencode.ai/inference/custom/conn_sample/chat/completions"
        )
        return sample("chat_completion.json")

    monkeypatch.setattr(instance, "_request_json", post)
    assert instance.generate_text(
        "custom-conn-sample/sample-connected-model",
        "Hello",
        allow_paid=True,
    ) == "Sample response."


def test_image_analysis_includes_base64_local_image(monkeypatch, tmp_path):
    instance = client(tmp_path)
    use_sample_catalog(monkeypatch, instance)
    image_path = tmp_path / "input.png"
    image_data = io.BytesIO()
    Image.new("RGB", (2, 2)).save(image_data, format="PNG")
    image_path.write_bytes(image_data.getvalue())

    def post(method, url, body=None, *, headers=None):
        if method == "GET" and url.endswith("/console/api/v1/models"):
            return sample("opencode_models.json")
        sent = body["messages"][0]["content"][1]["image_url"]["url"]
        assert sent.startswith("data:image/png;base64,")
        assert base64.b64decode(sent.split(",", 1)[1]) == image_data.getvalue()
        return sample("chat_completion.json")

    monkeypatch.setattr(instance, "_request_json", post)
    result = instance.analyze_image(
        "sample-paid-vision",
        "What's shown?",
        image_path,
        allow_paid=True,
    )

    assert result == "Sample response."


def test_image_generation_saves_sample_and_refuses_overwrite(monkeypatch, tmp_path):
    instance = client(tmp_path)
    use_sample_catalog(monkeypatch, instance)
    sample_data = sample("image_generation.json")

    def post(method, url, body=None, *, headers=None):
        if method == "GET" and url.endswith("/console/api/v1/models"):
            return sample("opencode_models.json")
        assert url == "https://opencode.ai/inference/openai/v1/images/generations"
        assert body["prompt"] == "A sample"
        return sample_data

    monkeypatch.setattr(instance, "_request_json", post)
    output = instance.generate_image(
        "sample-image-model",
        "A sample",
        "sample.png",
        provider="openai",
        allow_paid=True,
    )
    assert output.read_bytes() == b"sample-image"
    with pytest.raises(ValueError, match="Refusing to overwrite"):
        instance.generate_image(
            "sample-image-model",
            "A sample",
            "sample.png",
            provider="openai",
            allow_paid=True,
        )


def test_video_job_sample_lifecycle_downloads_output(monkeypatch, tmp_path):
    instance = client(tmp_path)
    use_sample_catalog(monkeypatch, instance)
    poll_count = 0

    def request(method, url, body=None, *, headers=None, authenticated=True):
        nonlocal poll_count
        if method == "GET" and url.endswith("/console/api/v1/models"):
            return sample("opencode_models.json")
        if method == "POST":
            assert url.endswith("/xai/v1/videos/generations")
            return sample("video_created.json")
        if url.endswith("/sample-request"):
            poll_count += 1
            return (
                sample("video_running.json")
                if poll_count == 1
                else sample("video_done.json")
            )
        assert url == "https://vidgen.x.ai/example/clip.mp4"
        assert authenticated is False
        return b"sample-video"

    monkeypatch.setattr(instance, "_request_json", request)
    monkeypatch.setattr(instance, "_request_bytes", request)
    monkeypatch.setattr("cve1.opencode.time.sleep", lambda _: None)

    output = instance.generate_video(
        "sample-video-model",
        "A video",
        "clip.mp4",
        poll_interval=0,
        allow_paid=True,
    )

    assert poll_count == 2
    assert output.read_bytes() == b"sample-video"


def test_video_analysis_enforces_frame_bound_and_sends_samples(monkeypatch, tmp_path):
    instance = client(tmp_path)
    use_sample_catalog(monkeypatch, instance)
    monkeypatch.setattr(
        instance,
        "_sample_video",
        lambda path, *, max_frames: [
            ("image/jpeg", b"frame") for _ in range(max_frames)
        ],
    )

    with pytest.raises(ValueError, match="max_frames"):
        instance.analyze_video(
            "sample-paid-vision",
            "Summarize",
            "video.mp4",
            max_frames=17,
            allow_paid=True,
        )

    def post(method, url, body=None, *, headers=None):
        if method == "GET" and url.endswith("/console/api/v1/models"):
            return sample("opencode_models.json")
        content = body["messages"][0]["content"]
        assert len(content) == 4
        assert all(item["type"] == "image_url" for item in content[1:])
        return sample("chat_completion.json")

    monkeypatch.setattr(instance, "_request_json", post)
    assert instance.analyze_video(
        "sample-paid-vision",
        "Summarize",
        "video.mp4",
        max_frames=3,
        allow_paid=True,
    ) == "Sample response."


def test_missing_key_and_http_error_are_actionable(monkeypatch, tmp_path):
    instance = OpenCodeClient(None, output_dir=tmp_path)
    with pytest.raises(OpenCodeError, match="OPENCODE_API_KEY"):
        instance.list_models()

    instance.api_key = "test-key"

    def fail(request, timeout):
        raise urllib.error.HTTPError(
            request.full_url, 401, "unauthorized", {}, None
        )

    monkeypatch.setattr(instance._api_opener, "open", fail)
    with pytest.raises(OpenCodeError, match="HTTP 401"):
        instance.list_models()


def test_output_path_must_stay_inside_outputs(tmp_path):
    instance = client(tmp_path / "outputs")
    with pytest.raises(ValueError, match="must be saved under"):
        instance._save_media("../outside.png", b"image", "image/png")


def test_media_cli_parses_output_before_multiword_prompt():
    args = build_parser().parse_args(
        [
            "generate-image",
            "provider/model",
            "outputs/lens.png",
            "A geometric lens diagram",
            "--allow-paid",
        ]
    )
    assert args.output == "outputs/lens.png"
    assert args.prompt == ["A geometric lens diagram"]
    assert args.allow_paid is True


def test_redirect_to_untrusted_host_is_refused():
    handler = _RestrictedRedirectHandler("opencode.ai")
    request = urllib.request.Request("https://opencode.ai/inference/v1/models")
    with pytest.raises(OpenCodeError, match="untrusted destination"):
        handler.redirect_request(
            request, None, 302, "Found", {}, "http://127.0.0.1:8000/steal"
        )


def test_response_body_limit_is_enforced(monkeypatch, tmp_path):
    instance = client(tmp_path)

    class OversizedResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self, amount):
            assert amount == MAX_JSON_RESPONSE_BYTES + 1
            return b"x" * amount

    class FakeOpener:
        def open(self, request, timeout):
            return OversizedResponse()

    monkeypatch.setattr(instance, "_api_opener", FakeOpener())
    with pytest.raises(OpenCodeError, match="byte limit"):
        instance.list_models()
