"""Offline tests for the Python AI SDK protocol and tool-call translation."""

import json
from typing import Any

import pytest

from cve1.ai_sdk import (
    Message,
    Model,
    OpenCodeAI,
    ToolCall,
    ToolSpec,
    Usage,
    aggregate_usage,
    build_tool_result,
    parse_usage,
)
from cve1.opencode import OpenCodeClient, OpenCodeError

CATALOG = {
    "opencode": {
        "id": "opencode",
        "models": {
            "sample-free-vision": {
                "id": "sample-free-vision",
                "cost": {"text": {"input": {"price": 0}, "output": {"price": 0}}},
                "modalities": {"input": ["text", "image"], "output": ["text"]},
                "api": {
                    "chat-completions": {
                        "base_url": "https://opencode.ai/inference/openai/v1"
                    }
                },
            },
            "sample-paid": {
                "id": "sample-paid",
                "cost": {"text": {"input": {"price": 0.5}, "output": {"price": 1.5}}},
                "modalities": {"input": ["text"], "output": ["text"]},
                "api": {
                    "chat-completions": {
                        "base_url": "https://opencode.ai/inference/openai/v1"
                    }
                },
            },
        },
    }
}

TOOL = ToolSpec(
    name="harness_health",
    description="Read local health counters.",
    parameters={"type": "object", "properties": {}, "additionalProperties": False},
)


def make_client(monkeypatch, responses: list[dict[str, Any]]) -> OpenCodeAI:
    client = OpenCodeClient("test-key", output_dir="outputs")
    calls: list[dict[str, Any]] = []

    def request(method, url, body=None, *, headers=None):
        if method == "GET" and url.endswith("/console/api/v1/models"):
            return CATALOG
        calls.append({"url": url, "body": body, "headers": headers or {}})
        return responses.pop(0)

    monkeypatch.setattr(client, "_request_json", request)
    return OpenCodeAI(client), calls


def model_for(protocol: str) -> Model:
    bases = {
        "chat-completions": "https://opencode.ai/inference/openai/v1",
        "responses": "https://opencode.ai/inference/openai/v1",
        "messages": "https://opencode.ai/inference/anthropic/v1",
        "generate-content": "https://opencode.ai/inference/google/v1beta",
    }
    return Model(
        provider_id="opencode",
        model_id="sample-paid",
        name="Sample Paid",
        cost={"text": {"input": {"price": 0.5}, "output": {"price": 1.5}}},
        modalities={"input": ["text"], "output": ["text"]},
        apis={protocol: {"base_url": bases[protocol]}},
    )


def test_chat_completions_tool_call_and_session_header(monkeypatch):
    response = {
        "id": "req-1",
        "choices": [
            {
                "message": {
                    "content": None,
                    "tool_calls": [
                        {
                            "id": "call_1",
                            "type": "function",
                            "function": {
                                "name": "harness_health",
                                "arguments": "{}",
                            },
                        }
                    ],
                }
            }
        ],
        "usage": {
            "prompt_tokens": 10,
            "completion_tokens": 4,
            "cost": 0.002,
            "opencode": {
                "billing_source": "balance",
                "list_cost": 0.002,
                "tokens": {"input": 10, "output": 4},
            },
        },
    }
    sdk, calls = make_client(
        monkeypatch, [response, {"choices": [{"message": {"content": "ok"}}]}]
    )
    result = sdk.generate_text(
        "sample-paid",
        [Message("user", "Check health")],
        tools=[TOOL],
        allow_paid=True,
        session_id="ses_demo_1",
    )
    assert result.tool_calls == (ToolCall("call_1", "harness_health", {}),)
    assert result.protocol == "chat-completions"
    assert result.usage.cost == 0.002
    assert result.usage.tokens == {"input": 10, "output": 4}
    assert result.usage.request_id == "req-1"
    assert calls[0]["headers"]["x-opencode-session"] == "ses_demo_1"
    assert calls[0]["body"]["tools"][0]["function"]["name"] == "harness_health"
    assert calls[0]["url"].endswith("/chat/completions")


@pytest.mark.parametrize("protocol", ["responses", "messages", "generate-content"])
def test_tool_calls_and_results_round_trip_on_native_protocols(monkeypatch, protocol):
    usage_key = "usageMetadata" if protocol == "generate-content" else "usage"
    if protocol == "responses":
        response = {
            "id": "resp_1",
            "output": [
                {
                    "type": "function_call",
                    "call_id": "call_resp",
                    "name": "harness_health",
                    "arguments": "{}",
                }
            ],
            usage_key: {"cost": 0.01, "opencode": {"billing_source": "balance"}},
        }
    elif protocol == "messages":
        response = {
            "id": "msg_1",
            "content": [
                {
                    "type": "tool_use",
                    "id": "call_msg",
                    "name": "harness_health",
                    "input": {},
                }
            ],
            usage_key: {"cost": 0.02, "opencode": {"billing_source": "balance"}},
        }
    else:
        response = {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {"functionCall": {"name": "harness_health", "args": {}}}
                        ]
                    }
                }
            ],
            usage_key: {"cost": 0.03, "opencode": {"billing_source": "balance"}},
        }
    answers = {
        "responses": {"output": [{"content": [{"type": "output_text", "text": "ok"}]}]},
        "messages": {"content": [{"type": "text", "text": "ok"}]},
        "generate-content": {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]},
    }
    sdk, calls = make_client(monkeypatch, [response, answers[protocol]])
    first = sdk.generate_text(
        model_for(protocol),
        [Message("user", "Check health")],
        tools=[TOOL],
        allow_paid=True,
    )
    assert len(first.tool_calls) == 1
    assert first.tool_calls[0].name == "harness_health"
    tool_result = build_tool_result(first.tool_calls[0], {"running": 0})
    second = sdk.generate_text(
        model_for(protocol),
        [
            Message("user", "Check health"),
            Message("assistant", "", first.tool_calls),
            tool_result,
        ],
        tools=[TOOL],
        allow_paid=True,
    )
    assert second.protocol == protocol
    body = calls[-1]["body"]
    if protocol == "responses":
        assert body["tools"][0]["type"] == "function"
        assert any(item.get("type") == "function_call_output" for item in body["input"])
    elif protocol == "messages":
        assert "input_schema" in body["tools"][0]
        assert body["messages"][-1]["content"][0]["type"] == "tool_result"
    else:
        assert "functionDeclarations" in body["tools"][0]
        assert "functionResponse" in body["contents"][-1]["parts"][0]


def test_free_model_and_missing_cost_consent_are_rejected(monkeypatch):
    sdk, _ = make_client(monkeypatch, [])
    with pytest.raises(OpenCodeError, match="only be used from within OpenCode"):
        sdk.generate_text(
            "sample-free-vision", [Message("user", "Hi")], allow_paid=True
        )
    with pytest.raises(OpenCodeError, match="confirm possible charges"):
        sdk.generate_text("sample-paid", [Message("user", "Hi")])
    with pytest.raises(ValueError, match="session_id"):
        sdk.generate_text(
            "sample-paid",
            [Message("user", "Hi")],
            allow_paid=True,
            session_id="bad\r\nInjected: 1",
        )


def test_usage_aggregation_and_tool_result_bounds():
    usage = aggregate_usage(
        [
            Usage(cost=0.1, list_cost=0.2, tokens={"input": 10}, request_id="a"),
            Usage(cost=0.3, tokens={"input": 5, "output": 3}, request_id="b"),
        ]
    )
    assert usage.cost == pytest.approx(0.4)
    assert usage.tokens == {"input": 15, "output": 3}
    assert usage.request_id == "b"
    parsed = parse_usage(
        {"usage": {"cost": 1.0, "opencode": {"billing_source": "byok"}}}
    )
    assert parsed.estimated is False
    call = ToolCall("id-1", "tool", {})
    assert len(build_tool_result(call, "x" * 30000).content) < 21000
    with pytest.raises(ValueError, match="JSON Schema"):
        ToolSpec("bad", "desc", {"type": "string"})
    assert json.loads(build_tool_result(call, {"ok": True}).content) == {"ok": True}
