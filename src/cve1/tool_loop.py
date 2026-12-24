"""Bounded model-driven tool-calling loop on top of the orchestration harness."""

from __future__ import annotations

import os
from collections.abc import Iterable
from dataclasses import dataclass

from cve1.ai_sdk import (
    Message,
    Model,
    ModelResponse,
    OpenCodeAI,
    ToolCall,
    ToolSpec,
    Usage,
    aggregate_usage,
    build_tool_result,
)
from cve1.orchestration import OrchestrationHarness, TaskContext

MAX_LOOP_STEPS = 16
MAX_ERROR_DETAIL = 400


@dataclass(frozen=True)
class LoopStep:
    """Non-sensitive record of one tool invocation inside a loop."""

    turn: int
    tool_name: str
    status: str


@dataclass(frozen=True)
class LoopResult:
    """Outcome of a bounded tool loop, including measured usage and lineage."""

    text: str
    stop_reason: str
    steps: int
    tool_steps: tuple[LoopStep, ...]
    usage: Usage
    model: str


class AgentLoop:
    """Run a bounded sequence of model turns and local tool executions."""

    def __init__(
        self,
        client: OpenCodeAI,
        tools: Iterable[ToolSpec] = (),
        *,
        max_steps: int = 8,
        harness: OrchestrationHarness | None = None,
        allow_paid: bool = False,
        session_id: str | None = None,
    ) -> None:
        if not 1 <= max_steps <= MAX_LOOP_STEPS:
            raise ValueError(f"max_steps must be between 1 and {MAX_LOOP_STEPS}.")
        self.client = client
        self.tools = {spec.name: spec for spec in tools}
        self.max_steps = max_steps
        self.harness = harness or client.client.harness
        self.allow_paid = allow_paid
        self.session_id = session_id

    def run(
        self,
        prompt: str,
        *,
        model: str | Model,
        context: TaskContext | None = None,
        allow_paid: bool | None = None,
    ) -> LoopResult:
        """Execute at most ``max_steps`` turns and return the final answer."""
        if not prompt.strip():
            raise ValueError("prompt must not be empty.")
        paid = self.allow_paid if allow_paid is None else allow_paid
        selected = self.client.resolve_model(model, allow_paid=paid)
        parent_id = context.task_id if context is not None else None
        messages = [Message(role="user", content=prompt)]
        usages = []
        records: list[LoopStep] = []
        last_response: ModelResponse | None = None
        for turn in range(1, self.max_steps + 1):
            step_context = TaskContext(parent_task_id=parent_id)
            response = self._invoke(
                lambda: self.client.generate_text(
                    selected,
                    messages,
                    tools=self.tools.values(),
                    allow_paid=paid,
                    session_id=self.session_id,
                ),
                service="opencode-tool-loop",
                context=step_context,
            )
            last_response = response
            usages.append(response.usage)
            messages.append(
                Message(
                    role="assistant",
                    content=response.text,
                    tool_calls=response.tool_calls,
                )
            )
            if not response.tool_calls:
                return LoopResult(
                    text=response.text,
                    stop_reason="answer",
                    steps=turn,
                    tool_steps=tuple(records),
                    usage=aggregate_usage(usages),
                    model=response.model,
                )
            records.extend(
                self._execute_calls(response.tool_calls, turn, parent_id, messages)
            )
        assert last_response is not None
        return LoopResult(
            text=last_response.text,
            stop_reason="max_steps",
            steps=self.max_steps,
            tool_steps=tuple(records),
            usage=aggregate_usage(usages),
            model=last_response.model,
        )

    def _invoke(self, operation, *, service: str, context: TaskContext):
        if self.harness is None:
            return operation()
        return self.harness.run(service, operation, retry_safe=False, context=context)

    def _execute_calls(
        self,
        calls: tuple[ToolCall, ...],
        turn: int,
        parent_id: str | None,
        messages: list[Message],
    ) -> list[LoopStep]:
        steps: list[LoopStep] = []
        for call in calls:
            spec = self.tools.get(call.name)
            if spec is None or spec.execute is None:
                messages.append(
                    build_tool_result(
                        call, f"Unknown tool: {call.name}", error=True
                    )
                )
                steps.append(LoopStep(turn, call.name, "unknown_tool"))
                continue
            tool_context = TaskContext(parent_task_id=parent_id)

            def execute(
                *, current_spec=spec, current_call=call
            ) -> object:
                return current_spec.execute(current_call.arguments)

            try:
                value = self._invoke(
                    execute,
                    service=f"tool:{call.name}",
                    context=tool_context,
                )
                messages.append(build_tool_result(call, value))
                steps.append(LoopStep(turn, call.name, "ok"))
            except Exception as error:
                detail = _sanitize_error(error)
                messages.append(build_tool_result(call, detail, error=True))
                steps.append(LoopStep(turn, call.name, "error"))
        return steps


def _sanitize_error(error: Exception) -> str:
    message = str(error).replace("\r", " ").replace("\n", " ")[:MAX_ERROR_DETAIL]
    key = os.getenv("OPENCODE_API_KEY")
    if key:
        message = message.replace(key, "[redacted]")
    return f"{type(error).__name__}: {message}"
