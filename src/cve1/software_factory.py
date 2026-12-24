"""Approval-gated, bounded CV software factory around the AI SDK tool loop."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cve1.ai_sdk import OpenCodeAI
from cve1.media_tool_calls import (
    ALL_MEDIA_OPERATIONS,
    ANALYSIS_OPERATIONS,
    media_tool_specs,
    run_media_tool_file,
)
from cve1.media_tools import LocalModelAdapter
from cve1.opencode import OpenCodeClient
from cve1.orchestration import OrchestrationHarness, TaskContext
from cve1.tool_loop import AgentLoop

CHECK_COMMANDS: dict[str, tuple[str, ...]] = {
    "pytest": (sys.executable, "-m", "pytest", "-q"),
    "ruff": (sys.executable, "-m", "ruff", "check", "."),
    "validate_site": (sys.executable, "scripts/validate_site.py"),
    "check_sensitive": (sys.executable, "scripts/check_sensitive.py", "--all"),
}
MAX_OUTPUT_CHARS = 2048
MAX_LOOP_STEPS = 4


@dataclass(frozen=True)
class FactoryStep:
    """One deterministic media tool step in a factory plan."""

    operation: str
    options: dict[str, Any] = field(default_factory=dict)
    model: str | None = None
    allow_paid: bool = False


@dataclass(frozen=True)
class FactorySpec:
    """Input contract for one bounded factory run."""

    title: str
    objective: str
    steps: tuple[FactoryStep, ...] = ()
    media_path: str | None = None
    model: str | None = None
    prompt: str | None = None
    allow_paid: bool = False

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> FactorySpec:
        """Validate a JSON factory specification."""
        if not isinstance(payload, dict):
            raise ValueError("Factory spec must be a JSON object.")
        title = payload.get("title")
        objective = payload.get("objective")
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Factory spec title is required.")
        if not isinstance(objective, str) or not objective.strip():
            raise ValueError("Factory spec objective is required.")
        raw_steps = payload.get("steps", [])
        if not isinstance(raw_steps, list):
            raise ValueError("Factory spec steps must be a list.")
        steps: list[FactoryStep] = []
        for item in raw_steps:
            if not isinstance(item, dict):
                raise ValueError("Each factory step must be an object.")
            operation = item.get("operation")
            if operation not in ALL_MEDIA_OPERATIONS:
                raise ValueError(f"Unsupported factory operation: {operation!r}")
            options = item.get("options", {})
            if not isinstance(options, dict):
                raise ValueError("Factory step options must be an object.")
            steps.append(
                FactoryStep(
                    operation=operation,
                    options=options,
                    model=item.get("model"),
                    allow_paid=bool(item.get("allow_paid", False)),
                )
            )
        return cls(
            title=title.strip(),
            objective=objective.strip(),
            steps=tuple(steps),
            media_path=payload.get("media_path"),
            model=payload.get("model"),
            prompt=payload.get("prompt"),
            allow_paid=bool(payload.get("allow_paid", False)),
        )


@dataclass(frozen=True)
class CheckResult:
    """Measured outcome of one allowlisted verification command."""

    name: str
    status: str
    returncode: int | None
    stdout: str = ""
    stderr: str = ""
    duration_ms: int | None = None


@dataclass(frozen=True)
class FactoryResult:
    """Summary of one bounded factory run."""

    run_id: str
    status: str
    stages: tuple[dict[str, str], ...]
    outputs: tuple[dict[str, Any], ...]
    checks: tuple[CheckResult, ...]
    loop_steps: tuple[dict[str, Any], ...]
    report_path: Path


class SoftwareFactory:
    """Plan, approve, execute media steps, verify, and record one CV run."""

    def __init__(
        self,
        *,
        root: str | Path = ".",
        output_dir: str | Path = "outputs/factory",
        harness: OrchestrationHarness | None = None,
        opencode: OpenCodeClient | None = None,
        local_models: LocalModelAdapter | None = None,
        check_timeout: float = 180,
        runner: Any = subprocess.run,
    ) -> None:
        if not 0 < check_timeout <= 600:
            raise ValueError("check_timeout must be between 0 and 600 seconds.")
        self.root = Path(root).expanduser().resolve()
        self.output_dir = Path(output_dir).expanduser().resolve()
        if not self.output_dir.is_relative_to(self.root):
            raise ValueError("Factory output directory must stay inside the root.")
        self.harness = harness
        self.client = opencode or OpenCodeClient()
        self.local_models = local_models or LocalModelAdapter(
            os.getenv("CVE1_MEDIA_MODEL_URL")
        )
        self.check_timeout = check_timeout
        self.runner = runner

    def run(
        self,
        spec: FactorySpec,
        *,
        approve: bool = False,
        use_model: bool = False,
        checks: tuple[str, ...] | None = None,
    ) -> FactoryResult:
        """Run all stages; nothing beyond planning happens without approval."""
        run_id = uuid.uuid4().hex[:12]
        stages: list[dict[str, str]] = []
        outputs: list[dict[str, Any]] = []
        check_results: list[CheckResult] = []
        loop_steps: list[dict[str, Any]] = []
        status = "ok"
        parent_id = TaskContext().task_id

        stages.append({"name": "spec", "status": "ok", "detail": spec.title})
        plan = [
            f"{index}. {step.operation} {json.dumps(step.options, sort_keys=True)}"
            for index, step in enumerate(spec.steps, start=1)
        ]
        if use_model:
            plan.append("optional bounded model tool loop")
        stages.append({"name": "plan", "status": "ok", "detail": "; ".join(plan)})
        media_dir = self.output_dir / "media" / run_id

        if not approve:
            stages.append(
                {
                    "name": "approval",
                    "status": "blocked",
                    "detail": "Pass approve=True to execute this plan.",
                }
            )
            status = "blocked"
        else:
            stages.append({"name": "approval", "status": "ok", "detail": "approved"})
            status = self._execute_steps(
                spec, parent_id, stages, outputs, media_dir
            )
            if status == "ok" and use_model:
                loop_status = self._execute_loop(
                    spec, parent_id, loop_steps, media_dir
                )
                stages.append(
                    {
                        "name": "model_loop",
                        "status": loop_status[0],
                        "detail": loop_status[1],
                    }
                )
                if loop_status[0] != "ok":
                    status = "failed"
            selected_checks = tuple(CHECK_COMMANDS) if checks is None else checks
            check_results = self._verify(selected_checks, stages)
            if any(item.status != "ok" for item in check_results):
                status = "failed"

        report_dir = self.output_dir / f"run-{run_id}"
        report_dir.mkdir(parents=True, exist_ok=True)
        report_path = report_dir / "report.json"
        report = {
            "run_id": run_id,
            "status": status,
            "title": spec.title,
            "objective": spec.objective,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "stages": stages,
            "outputs": outputs,
            "checks": [asdict(item) for item in check_results],
            "loop_steps": loop_steps,
        }
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        (report_dir / "report.md").write_text(
            _render_report(report), encoding="utf-8"
        )
        return FactoryResult(
            run_id=run_id,
            status=status,
            stages=tuple(stages),
            outputs=tuple(outputs),
            checks=tuple(check_results),
            loop_steps=tuple(loop_steps),
            report_path=report_path,
        )

    def _execute_steps(
        self,
        spec: FactorySpec,
        parent_id: str,
        stages: list[dict[str, str]],
        outputs: list[dict[str, Any]],
        media_dir: Path,
    ) -> str:
        source = spec.media_path
        for index, step in enumerate(spec.steps, start=1):
            if source is not None and step.operation in ANALYSIS_OPERATIONS:
                paid = step.allow_paid or spec.allow_paid
                if not paid:
                    stages.append(
                        {
                            "name": f"step_{index}",
                            "status": "failed",
                            "detail": (
                                f"{step.operation} requires explicit allow_paid "
                                "confirmation."
                            ),
                        }
                    )
                    return "failed"
            def operation(*, current_source=source, current_step=step):
                return run_media_tool_file(
                    current_source,
                    current_step.operation,
                    options=current_step.options,
                    model=current_step.model,
                    allow_paid=current_step.allow_paid or spec.allow_paid,
                    output_dir=media_dir,
                    opencode=self.client,
                    local_models=self.local_models,
                )

            try:
                if self.harness is None:
                    result = operation()
                else:
                    result = self.harness.run(
                        f"factory:{step.operation}",
                        operation,
                        retry_safe=False,
                        context=TaskContext(parent_task_id=parent_id),
                    )
            except Exception as error:
                stages.append(
                    {
                        "name": f"step_{index}",
                        "status": "failed",
                        "detail": f"{type(error).__name__}: {str(error)[:300]}",
                    }
                )
                return "failed"
            if result.get("kind") == "media":
                source = result["output_path"]
                result["output_path"] = _relative(result["output_path"], self.root)
            outputs.append(result)
            stages.append(
                {"name": f"step_{index}", "status": "ok", "detail": step.operation}
            )
        return "ok"

    def _execute_loop(
        self,
        spec: FactorySpec,
        parent_id: str,
        loop_steps: list[dict[str, Any]],
        media_dir: Path,
    ) -> tuple[str, str]:
        if not spec.model or not spec.prompt:
            return ("blocked", "model_loop requires spec.model and spec.prompt.")
        if not spec.allow_paid:
            return ("blocked", "model_loop requires explicit allow_paid confirmation.")
        try:
            loop = AgentLoop(
                OpenCodeAI(self.client),
                media_tool_specs(
                    output_dir=media_dir,
                    opencode=self.client,
                    local_models=self.local_models,
                    harness=self.harness,
                    allow_paid=spec.allow_paid,
                ),
                max_steps=MAX_LOOP_STEPS,
                harness=self.harness,
                allow_paid=spec.allow_paid,
            )
            result = loop.run(
                spec.prompt,
                model=spec.model,
                context=TaskContext(parent_task_id=parent_id),
            )
        except Exception as error:
            return ("failed", f"{type(error).__name__}: {str(error)[:300]}")
        loop_steps.extend(
            {
                "turn": step.turn,
                "tool_name": step.tool_name,
                "status": step.status,
            }
            for step in result.tool_steps
        )
        return ("ok", f"stop_reason={result.stop_reason}, steps={result.steps}")

    def _verify(
        self, names: tuple[str, ...], stages: list[dict[str, str]]
    ) -> list[CheckResult]:
        results: list[CheckResult] = []
        for name in names:
            command = CHECK_COMMANDS.get(name)
            if command is None:
                results.append(CheckResult(name, "failed", None))
                stages.append(
                    {
                        "name": f"verify_{name}",
                        "status": "failed",
                        "detail": "unknown check",
                    }
                )
                continue
            try:
                started = time.monotonic()
                completed = self.runner(
                    command,
                    cwd=self.root,
                    capture_output=True,
                    text=True,
                    timeout=self.check_timeout,
                    check=False,
                )
                elapsed_ms = int((time.monotonic() - started) * 1000)
                stdout = str(completed.stdout)[-MAX_OUTPUT_CHARS:]
                stderr = str(completed.stderr)[-MAX_OUTPUT_CHARS:]
                ok = completed.returncode == 0
                results.append(
                    CheckResult(
                        name,
                        "ok" if ok else "failed",
                        int(completed.returncode),
                        stdout,
                        stderr,
                        elapsed_ms,
                    )
                )
                stages.append(
                    {
                        "name": f"verify_{name}",
                        "status": "ok" if ok else "failed",
                        "detail": f"exit={completed.returncode}",
                    }
                )
            except (OSError, subprocess.TimeoutExpired) as error:
                results.append(
                    CheckResult(name, "failed", None, "", str(error)[:MAX_OUTPUT_CHARS])
                )
                stages.append(
                    {
                        "name": f"verify_{name}",
                        "status": "failed",
                        "detail": f"{type(error).__name__}: {str(error)[:200]}",
                    }
                )
        return results


def _relative(path: str | Path, root: Path) -> str:
    candidate = Path(path)
    try:
        return str(candidate.relative_to(root))
    except ValueError:
        return str(candidate)


def _render_report(report: dict[str, Any]) -> str:
    lines = [
        f"# Factory Run {report['run_id']}",
        "",
        f"- Status: {report['status']}",
        f"- Title: {report['title']}",
        f"- Objective: {report['objective']}",
        f"- Timestamp: {report['timestamp']}",
        "",
        "## Stages",
        "",
        "| Stage | Status | Detail |",
        "|---|---|---|",
    ]
    for stage in report["stages"]:
        lines.append(
            f"| {stage['name']} | {stage['status']} | "
            f"{str(stage['detail']).replace('|', '/')[:240]} |"
        )
    lines.extend(["", "## Verification", ""])
    if report["checks"]:
        for check in report["checks"]:
            lines.append(
                f"- `{check['name']}`: {check['status']} "
                f"(exit={check['returncode']}, {check.get('duration_ms')} ms)"
            )
    else:
        lines.append("- No checks were run.")
    lines.extend(["", "## Derived outputs", ""])
    if report["outputs"]:
        for output in report["outputs"]:
            destination = output.get("output_path", "analysis")
            lines.append(f"- {output.get('operation')}: {destination}")
    else:
        lines.append("- None.")
    return "\n".join(lines) + "\n"
