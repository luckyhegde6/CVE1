"""AI-SDK tool calls for local image/video processing and hosted media APIs."""

from __future__ import annotations

import base64
import os
from dataclasses import asdict
from pathlib import Path
from typing import Any

from cve1.ai_sdk import ToolSpec
from cve1.media_tools import (
    MAX_IMAGE_BYTES,
    MAX_VIDEO_BYTES,
    LocalModelAdapter,
    execute_media_tool,
)
from cve1.opencode import MAX_VIDEO_FRAMES, OpenCodeClient
from cve1.orchestration import OrchestrationHarness

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif"}
VIDEO_SUFFIXES = {".mp4", ".avi", ".mov", ".mkv"}
TRANSFORM_OPERATIONS = {"process", "enhance", "resize", "convert", "deblur", "mask"}
ANALYSIS_OPERATIONS = {"tagify", "classify", "extract-date"}
ALL_MEDIA_OPERATIONS = TRANSFORM_OPERATIONS | ANALYSIS_OPERATIONS
MAX_ANALYSIS_TEXT = 20000


def run_media_tool_file(
    path: str | Path,
    operation: str,
    *,
    options: dict[str, Any] | None = None,
    model: str | None = None,
    allow_paid: bool = False,
    output_dir: str | Path = "outputs",
    opencode: OpenCodeClient | None = None,
    local_models: LocalModelAdapter | None = None,
) -> dict[str, Any]:
    """Run one media operation on a local file and write derived output safely."""
    if operation not in ALL_MEDIA_OPERATIONS:
        raise ValueError(f"Unsupported media operation: {operation}")
    source = Path(path).expanduser()
    if not source.is_file():
        raise FileNotFoundError(f"Input media does not exist: {source}")
    suffix = source.suffix.lower()
    if suffix in IMAGE_SUFFIXES:
        media_type = "image"
        byte_limit = MAX_IMAGE_BYTES
    elif suffix in VIDEO_SUFFIXES:
        media_type = "video"
        byte_limit = MAX_VIDEO_BYTES
    else:
        raise ValueError(f"Unsupported media file extension: {suffix}")
    if source.stat().st_size > byte_limit:
        raise ValueError(f"Input media exceeds the {byte_limit}-byte limit.")
    request: dict[str, Any] = {
        "media_type": media_type,
        "operation": operation,
        "filename": source.name,
        "content_base64": base64.b64encode(source.read_bytes()).decode("ascii"),
        "options": options or {},
        "allow_paid": bool(allow_paid),
    }
    if model is not None:
        request["model"] = model
    result = execute_media_tool(
        request,
        opencode=opencode or OpenCodeClient(),
        local_models=local_models
        or LocalModelAdapter(os.getenv("CVE1_MEDIA_MODEL_URL")),
    )
    if result["kind"] == "analysis":
        analysis: dict[str, Any] = {
            "status": "ok",
            "kind": "analysis",
            "operation": operation,
            "text": str(result.get("text", ""))[:MAX_ANALYSIS_TEXT],
            "parsed": result.get("parsed"),
        }
        if "date_evidence" in result:
            analysis["date_evidence"] = result["date_evidence"]
        return analysis
    destination = _save_output(
        source.stem,
        operation,
        result["filename"],
        result["content_base64"],
        output_dir,
    )
    return {
        "status": "ok",
        "kind": "media",
        "operation": operation,
        "output_path": str(destination),
        "mime_type": result["mime_type"],
        "bytes": destination.stat().st_size,
    }


def _save_output(
    stem: str, operation: str, filename: str, encoded: str, output_dir: str | Path
) -> Path:
    root = Path(output_dir).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    suffix = Path(filename).suffix
    if suffix.lower() not in IMAGE_SUFFIXES | VIDEO_SUFFIXES:
        raise ValueError(f"Unsupported derived media suffix: {suffix}")
    safe_stem = "".join(
        char if char.isalnum() or char in "-_" else "_" for char in stem
    )
    destination = (root / f"{safe_stem[:80]}-{operation}{suffix}").resolve()
    if not destination.is_relative_to(root):
        raise ValueError("Derived media must stay inside the output directory.")
    try:
        with destination.open("xb") as file:
            file.write(base64.b64decode(encoded, validate=True))
    except FileExistsError as error:
        raise ValueError(
            f"Refusing to overwrite existing output: {destination}"
        ) from error
    return destination


def media_tool_specs(
    *,
    output_dir: str | Path = "outputs",
    opencode: OpenCodeClient | None = None,
    local_models: LocalModelAdapter | None = None,
    harness: OrchestrationHarness | None = None,
    allow_paid: bool = False,
) -> tuple[ToolSpec, ...]:
    """Return the registered image and video tool schemas and handlers."""
    client = opencode or OpenCodeClient()
    adapter = local_models or LocalModelAdapter(os.getenv("CVE1_MEDIA_MODEL_URL"))

    def process_media(arguments: dict[str, Any]) -> dict[str, Any]:
        operation = arguments["operation"]
        paid = (
            _confirm_paid(arguments, allow_paid)
            if operation in ANALYSIS_OPERATIONS
            else False
        )
        return run_media_tool_file(
            arguments["path"],
            operation,
            options=arguments.get("options") or {},
            model=arguments.get("model"),
            allow_paid=paid,
            output_dir=output_dir,
            opencode=client,
            local_models=adapter,
        )

    def analyze_video_frames(arguments: dict[str, Any]) -> dict[str, Any]:
        _confirm_paid(arguments, allow_paid)
        return {
            "status": "ok",
            "text": client.analyze_video(
                arguments["model"],
                arguments["prompt"],
                arguments["video_path"],
                max_frames=int(arguments.get("max_frames", 8)),
                allow_paid=True,
            ),
        }

    def generate_image_tool(arguments: dict[str, Any]) -> dict[str, Any]:
        _confirm_paid(arguments, allow_paid)
        path = client.generate_image(
            arguments["model"],
            arguments["prompt"],
            arguments["output_path"],
            provider=arguments.get("provider", "openai"),
            allow_paid=True,
        )
        return {"status": "ok", "output_path": str(path)}

    def generate_video_tool(arguments: dict[str, Any]) -> dict[str, Any]:
        _confirm_paid(arguments, allow_paid)
        path = client.generate_video(
            arguments["model"],
            arguments["prompt"],
            arguments["output_path"],
            duration=int(arguments.get("duration", 6)),
            resolution=arguments.get("resolution", "720p"),
            aspect_ratio=arguments.get("aspect_ratio", "16:9"),
            allow_paid=True,
        )
        return {"status": "ok", "output_path": str(path)}

    def harness_health(arguments: dict[str, Any]) -> dict[str, Any]:
        if harness is None:
            return {"status": "unavailable", "reason": "no harness configured"}
        return {"status": "ok", "health": asdict(harness.health())}

    return (
        ToolSpec(
            name="process_media",
            description=(
                "Transform or analyze a local image/video file. Operations: "
                "process (gray/blur/edges/threshold), enhance (global/clahe), "
                "resize, convert, deblur and mask (local model adapter required), "
                "tagify, classify, extract-date (hosted vision; allow_paid "
                "required). Raw input is never modified; derived media is "
                "written under outputs."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "path": {"type": "string", "description": "local image/video path"},
                    "operation": {
                        "type": "string",
                        "enum": sorted(ALL_MEDIA_OPERATIONS),
                    },
                    "options": {"type": "object"},
                    "model": {"type": "string"},
                    "allow_paid": {"type": "boolean"},
                },
                "required": ["path", "operation"],
                "additionalProperties": False,
            },
            execute=process_media,
        ),
        ToolSpec(
            name="analyze_video_frames",
            description=(
                "Sample up to 16 local video frames as JPEG and send only those "
                "frames to an image-capable OpenCode model. Requires allow_paid."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "video_path": {"type": "string"},
                    "model": {"type": "string"},
                    "prompt": {"type": "string"},
                    "max_frames": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": MAX_VIDEO_FRAMES,
                    },
                    "allow_paid": {"type": "boolean"},
                },
                "required": ["video_path", "model", "prompt"],
                "additionalProperties": False,
            },
            execute=analyze_video_frames,
        ),
        ToolSpec(
            name="generate_image",
            description=(
                "Generate a derived image with a paid OpenCode image model "
                "(native provider family selected with provider). Requires "
                "allow_paid; writes a new file under outputs."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "model": {"type": "string"},
                    "prompt": {"type": "string"},
                    "output_path": {"type": "string"},
                    "provider": {
                        "type": "string",
                        "enum": ["openai", "google", "xai", "minimax", "openrouter"],
                    },
                    "allow_paid": {"type": "boolean"},
                },
                "required": ["model", "prompt", "output_path"],
                "additionalProperties": False,
            },
            execute=generate_image_tool,
        ),
        ToolSpec(
            name="generate_video",
            description=(
                "Create and poll a paid OpenCode video job, then download its "
                "result into outputs. Requires allow_paid."
            ),
            parameters={
                "type": "object",
                "properties": {
                    "model": {"type": "string"},
                    "prompt": {"type": "string"},
                    "output_path": {"type": "string"},
                    "duration": {"type": "integer", "minimum": 1, "maximum": 15},
                    "resolution": {"type": "string"},
                    "aspect_ratio": {"type": "string"},
                    "allow_paid": {"type": "boolean"},
                },
                "required": ["model", "prompt", "output_path"],
                "additionalProperties": False,
            },
            execute=generate_video_tool,
        ),
        ToolSpec(
            name="harness_health",
            description=(
                "Read bounded queue, circuit, and lifecycle health counters "
                "without prompts, credentials, or media payloads."
            ),
            parameters={
                "type": "object",
                "properties": {},
                "additionalProperties": False,
            },
            execute=harness_health,
        ),
    )


def _confirm_paid(arguments: dict[str, Any], default_allow_paid: bool) -> bool:
    paid = arguments.get("allow_paid", default_allow_paid)
    if not isinstance(paid, bool):
        raise ValueError("allow_paid must be a boolean.")
    if not paid:
        raise ValueError(
            "Hosted model calls require explicit allow_paid=True confirmation."
        )
    return True
