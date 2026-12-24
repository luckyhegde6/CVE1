"""Offline tests for the bounded AI SDK tool-calling loop."""

import pytest

from cve1.ai_sdk import Message, Model, OpenCodeAI, ToolSpec
from cve1.opencode import OpenCodeClient
from cve1.orchestration import OrchestrationHarness, TaskContext
from cve1.tool_loop import AgentLoop

MODEL = Model(
    provider_id="opencode",
    model_id="sample-paid",
    name="Sample Paid",
    cost={"text": {"input": {"price": 0.5}, "output": {"price": 1.5}}},
    modalities={"input": ["text"], "output": ["text"]},
    apis={
        "chat-completions": {
            "base_url": "https://opencode.ai/inference/openai/v1"
        }
    },
)


def tool_response(name: str, arguments: dict[str, object]) -> dict[str, object]:
    return {
        "choices": [
            {
                "message": {
                    "content": None,
                    "tool_calls": [
                        {
                            "id": f"call-{name}",
                            "type": "function",
                            "function": {
                                "name": name,
                                "arguments": str(arguments).replace("'", '"'),
                            },
                        }
                    ],
                }
            }
        ],
        "usage": {"cost": 0.01, "opencode": {"billing_source": "balance"}},
    }


def answer_response(text: str) -> dict[str, object]:
    return {
        "choices": [{"message": {"content": text}}],
        "usage": {"cost": 0.02, "opencode": {"billing_source": "balance"}},
    }


def test_loop_executes_tools_and_stops_on_answer(monkeypatch):
    seen: list[str] = []
    responses = [
        tool_response("echo", {"value": "hello"}),
        answer_response("done"),
    ]
    client = OpenCodeClient("test-key")
    monkeypatch.setattr(
        client,
        "_request_json",
        lambda *args, **kwargs: responses.pop(0),
    )
    tool = ToolSpec(
        name="echo",
        description="Echo a value.",
        parameters={"type": "object", "properties": {"value": {"type": "string"}}},
        execute=lambda args: seen.append(args["value"]) or {"echoed": args["value"]},
    )
    loop = AgentLoop(OpenCodeAI(client), [tool], max_steps=4, allow_paid=True)
    result = loop.run("Do the work", model=MODEL)
    assert result.stop_reason == "answer"
    assert result.steps == 2
    assert seen == ["hello"]
    assert [(step.tool_name, step.status) for step in result.tool_steps] == [
        ("echo", "ok")
    ]
    assert result.usage.cost == pytest.approx(0.03)


def test_loop_enforces_max_steps_and_reports_unknown_and_failed_tools(monkeypatch):
    responses = [
        tool_response("missing_tool", {}),
        tool_response("boom", {}),
        tool_response("missing_tool", {}),
        tool_response("boom", {}),
    ]
    client = OpenCodeClient("test-key")
    monkeypatch.setattr(
        client, "_request_json", lambda *args, **kwargs: responses.pop(0)
    )
    boom = ToolSpec(
        name="boom",
        description="Fail with an error.",
        parameters={"type": "object", "properties": {}},
        execute=lambda args: (_ for _ in ()).throw(ValueError("bad input")),
    )
    with OrchestrationHarness(max_workers=1, queue_capacity=0) as harness:
        loop = AgentLoop(
            OpenCodeAI(client),
            [boom],
            max_steps=2,
            harness=harness,
            allow_paid=True,
        )
        context = TaskContext()
        result = loop.run("Keep going", model=MODEL, context=context)
    assert result.stop_reason == "max_steps"
    assert result.steps == 2
    assert [step.status for step in result.tool_steps] == ["unknown_tool", "error"]
    assert all(step.tool_name in {"missing_tool", "boom"} for step in result.tool_steps)
    health = harness.health()
    assert health.succeeded == 2
    assert health.failed == 1
    assert any(
        event.parent_task_id == context.task_id for event in health.recent_events
    )


def test_loop_handles_reentrant_client_with_single_worker(monkeypatch):
    """A tool calling OpenCodeClient with the same harness must not deadlock."""
    responses = [
        tool_response("nested", {}),
        answer_response("ok"),
    ]
    client = OpenCodeClient("test-key")

    def request(method, url, body=None, *, headers=None):
        if method == "GET" and url.endswith("/console/api/v1/models"):
            return {"opencode": {"id": "opencode", "models": {}}}
        return responses.pop(0)

    monkeypatch.setattr(client, "_request_json", request)
    with OrchestrationHarness(max_workers=1, queue_capacity=0) as harness:
        client.harness = harness
        tool = ToolSpec(
            name="nested",
            description="Call an OpenCode request from inside a harness worker.",
            parameters={"type": "object", "properties": {}},
            execute=lambda args: client.list_models(),
        )
        loop = AgentLoop(
            OpenCodeAI(client),
            [tool],
            max_steps=3,
            harness=harness,
            allow_paid=True,
        )
        result = loop.run("Check nested call", model=MODEL)
    assert result.stop_reason == "answer"
    assert [step.status for step in result.tool_steps] == ["ok"]


def test_loop_validates_prompt_and_step_bounds():
    client = OpenCodeClient("test-key")
    with pytest.raises(ValueError, match="max_steps"):
        AgentLoop(OpenCodeAI(client), max_steps=99)
    loop = AgentLoop(OpenCodeAI(client), max_steps=2, allow_paid=True)
    with pytest.raises(ValueError, match="prompt"):
        loop.run("  ", model=MODEL)
    assert Message("tool", "x", tool_call_id="id-1").role == "tool"
