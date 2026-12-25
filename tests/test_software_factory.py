"""Offline tests for the approval-gated, bounded software factory."""

import json
import subprocess
from pathlib import Path

import pytest
from PIL import Image

from cve1.orchestration import OrchestrationHarness
from cve1.software_factory import FactorySpec, SoftwareFactory


def make_image(path: Path) -> None:
    Image.new("RGB", (12, 8), (60, 90, 120)).save(path)


def fake_runner(exit_codes: dict[str, int]):
    def run(command, *, cwd, capture_output, text, timeout, check):
        name = (
            "pytest"
            if "-m" in command and "pytest" in command
            else "ruff"
            if "-m" in command and "ruff" in command
            else Path(command[-1]).stem
        )
        code = exit_codes.get(name, 0)
        return subprocess.CompletedProcess(
            command, code, stdout=f"{name} stdout", stderr=f"{name} stderr"
        )

    return run


def test_spec_validation_rejects_invalid_input():
    with pytest.raises(ValueError, match="title"):
        FactorySpec.from_dict({"objective": "x"})
    with pytest.raises(ValueError, match="steps"):
        FactorySpec.from_dict({"title": "t", "objective": "o", "steps": "bad"})
    with pytest.raises(ValueError, match="Unsupported factory operation"):
        FactorySpec.from_dict(
            {"title": "t", "objective": "o", "steps": [{"operation": "rm_rf"}]}
        )


def test_dry_run_plans_without_executing(tmp_path):
    source = tmp_path / "sample.png"
    make_image(source)
    spec = FactorySpec.from_dict(
        {
            "title": "Dry run",
            "objective": "Plan one transform",
            "steps": [{"operation": "process", "options": {"action": "gray"}}],
            "media_path": str(source),
        }
    )
    factory = SoftwareFactory(
        root=tmp_path,
        output_dir=tmp_path / "outputs" / "factory",
        runner=fake_runner({}),
    )
    result = factory.run(spec)
    assert result.status == "blocked"
    assert result.outputs == ()
    assert result.checks == ()
    report = json.loads(result.report_path.read_text(encoding="utf-8"))
    assert report["stages"][-1]["status"] == "blocked"
    assert (result.report_path.parent / "report.md").is_file()
    assert not list((tmp_path / "outputs" / "factory" / "media").glob("*"))


def test_approved_factory_runs_media_steps_and_reports_measured_checks(tmp_path):
    source = tmp_path / "sample.png"
    make_image(source)
    original = source.read_bytes()
    spec = FactorySpec.from_dict(
        {
            "title": "Transform chain",
            "objective": "Apply gray then resize",
            "media_path": str(source),
            "steps": [
                {"operation": "process", "options": {"action": "gray"}},
                {
                    "operation": "resize",
                    "options": {"width": 6, "height": 4, "keep_aspect": False},
                },
            ],
        }
    )
    with OrchestrationHarness(max_workers=2, queue_capacity=2) as harness:
        factory = SoftwareFactory(
            root=tmp_path,
            output_dir=tmp_path / "outputs" / "factory",
            harness=harness,
            runner=fake_runner({"pytest": 1}),
        )
        result = factory.run(spec, approve=True, checks=("pytest", "ruff"))
    assert result.status == "failed"
    assert len(result.outputs) == 2
    assert [check.returncode for check in result.checks] == [1, 0]
    assert [check.status for check in result.checks] == ["failed", "ok"]
    assert all(
        (tmp_path / item["output_path"]).is_file() for item in result.outputs
    )
    assert source.read_bytes() == original
    assert harness.health().succeeded >= 2
    assert "- `pytest`: failed (exit=1," in (
        result.report_path.parent / "report.md"
    ).read_text(encoding="utf-8")
    assert result.checks[0].duration_ms is not None


def test_hosted_step_without_consent_and_model_loop_are_blocked(tmp_path):
    source = tmp_path / "sample.png"
    make_image(source)
    spec = FactorySpec.from_dict(
        {
            "title": "Needs consent",
            "objective": "Analyze image",
            "media_path": str(source),
            "steps": [{"operation": "tagify", "model": "paid-vision"}],
            "model": "paid-vision",
            "prompt": "Describe",
        }
    )
    factory = SoftwareFactory(
        root=tmp_path,
        output_dir=tmp_path / "outputs" / "factory",
        runner=fake_runner({}),
    )
    result = factory.run(spec, approve=True, use_model=True, checks=())
    assert result.status == "failed"
    assert result.stages[3]["status"] == "failed"
    assert "allow_paid" in result.stages[3]["detail"]

    approved_model = FactorySpec.from_dict(
        {
            "title": "Model loop needs consent",
            "objective": "Check gating",
            "allow_paid": False,
            "model": "paid-vision",
            "prompt": "Describe",
        }
    )
    result = factory.run(approved_model, approve=True, use_model=True, checks=())
    assert result.stages[-1]["name"] == "model_loop"
    assert result.stages[-1]["status"] == "blocked"
