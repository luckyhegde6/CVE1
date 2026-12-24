"""Offline tests for image and video media tool calls."""

from pathlib import Path

import cv2
import numpy as np
import pytest
from PIL import Image

from cve1.media_tool_calls import media_tool_specs, run_media_tool_file
from cve1.media_tools import ModelServiceUnavailable
from cve1.opencode import OpenCodeClient
from cve1.orchestration import OrchestrationHarness


def make_image(path):
    array = np.full((16, 24, 3), 80, dtype=np.uint8)
    array[4:12, 6:18] = (200, 120, 40)
    Image.fromarray(cv2.cvtColor(array, cv2.COLOR_BGR2RGB)).save(path)


def make_video(path, frames=4):
    writer = cv2.VideoWriter(
        str(path), cv2.VideoWriter_fourcc(*"mp4v"), 5.0, (24, 16), True
    )
    assert writer.isOpened()
    try:
        for index in range(frames):
            frame = np.full((16, 24, 3), 40 + index * 20, dtype=np.uint8)
            writer.write(frame)
    finally:
        writer.release()


def test_local_image_tool_calls_write_derived_outputs(tmp_path):
    source = tmp_path / "input.png"
    make_image(source)
    original = source.read_bytes()
    output_dir = tmp_path / "outputs"
    specs = {spec.name: spec for spec in media_tool_specs(output_dir=output_dir)}
    assert set(specs) == {
        "process_media",
        "analyze_video_frames",
        "generate_image",
        "generate_video",
        "harness_health",
    }
    for operation, options in (
        ("process", {"action": "blur", "kernel": 3}),
        ("enhance", {"method": "clahe"}),
        ("resize", {"width": 12, "height": 8, "keep_aspect": False}),
        ("convert", {"format": "webp"}),
    ):
        result = specs["process_media"].execute(
            {"path": str(source), "operation": operation, "options": options}
        )
        assert result["status"] == "ok"
        destination = output_dir / Path(result["output_path"]).name
        assert destination.is_file()
        assert destination.stat().st_size > 0
    assert source.read_bytes() == original
    with pytest.raises(ValueError, match="Refusing to overwrite"):
        run_media_tool_file(
            source, "process", options={"action": "gray"}, output_dir=output_dir
        )


def test_video_tool_call_and_analysis_capabilities(tmp_path):
    source = tmp_path / "clip.mp4"
    make_video(source)
    output_dir = tmp_path / "outputs"
    result = run_media_tool_file(
        source, "convert", options={"format": "mp4"}, output_dir=output_dir
    )
    assert result["kind"] == "media"
    assert (output_dir / "clip-convert.mp4").is_file()
    with pytest.raises(ModelServiceUnavailable, match="local model service"):
        run_media_tool_file(source, "deblur", output_dir=output_dir)
    with pytest.raises(ValueError, match="allow_paid"):
        run_media_tool_file(
            source,
            "tagify",
            model="sample-paid-vision",
            output_dir=output_dir,
            opencode=OpenCodeClient("test-key"),
        )


def test_hosted_tool_calls_use_explicit_consent(tmp_path, monkeypatch):
    client = OpenCodeClient("test-key", output_dir=tmp_path / "outputs")
    calls = []

    def fake_request(method, url, body=None, *, headers=None):
        calls.append(url)
        if url.endswith("/console/api/v1/models"):
            return {
                "opencode": {
                    "id": "opencode",
                    "models": {
                        "paid-vision": {
                            "id": "paid-vision",
                            "cost": {
                                "text": {
                                    "input": {"price": 1},
                                    "output": {"price": 2},
                                }
                            },
                            "modalities": {
                                "input": ["text", "image"],
                                "output": ["text"],
                            },
                            "api": {
                                "chat-completions": {
                                    "base_url": "https://opencode.ai/inference/openai/v1"
                                }
                            },
                        }
                    },
                }
            }
        return {
            "choices": [{"message": {"content": "Sample response."}}]
        }

    monkeypatch.setattr(client, "_request_json", fake_request)
    monkeypatch.setattr(
        client,
        "_sample_video",
        lambda path, *, max_frames: [("image/jpeg", b"frame") for _ in range(2)],
    )
    specs = {spec.name: spec for spec in media_tool_specs(opencode=client)}
    with pytest.raises(ValueError, match="allow_paid"):
        specs["analyze_video_frames"].execute(
            {"video_path": "clip.mp4", "model": "paid-vision", "prompt": "Describe"}
        )
    analysis = specs["analyze_video_frames"].execute(
        {
            "video_path": "clip.mp4",
            "model": "paid-vision",
            "prompt": "Describe",
            "max_frames": 2,
            "allow_paid": True,
        }
    )
    assert analysis == {"status": "ok", "text": "Sample response."}
    with pytest.raises(ValueError, match="allow_paid"):
        specs["generate_image"].execute(
            {"model": "paid-vision", "prompt": "A shape", "output_path": "sample.png"}
        )


def test_harness_health_tool_reports_snapshot():
    with OrchestrationHarness(max_workers=2, queue_capacity=2) as harness:
        specs = {spec.name: spec for spec in media_tool_specs(harness=harness)}
        result = specs["harness_health"].execute({})
        assert result["status"] == "ok"
        assert result["health"]["max_workers"] == 2
    specs = {spec.name: spec for spec in media_tool_specs()}
    assert specs["harness_health"].execute({})["status"] == "unavailable"
