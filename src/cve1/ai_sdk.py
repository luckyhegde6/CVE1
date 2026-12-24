"""Python counterpart of OpenCode's AI SDK provider semantics.

Uses the documented Console HTTP protocols directly: catalog-driven API
selection, session headers, usage/cost metadata, and JSON-Schema tool calls
across Chat Completions, Responses, Anthropic Messages, and Gemini
``generateContent``.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from cve1.opencode import Model, OpenCodeClient, OpenCodeError

SESSION_ID_PATTERN = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")
MAX_TOOL_RESULT_CHARS = 20000


@dataclass(frozen=True)
class ToolSpec:
    """A JSON-Schema tool exposed to a model and its local handler."""

    name: str
    description: str
    parameters: dict[str, Any]
    execute: Any = None

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", self.name):
            raise ValueError("tool name must be 1-64 ASCII letters, digits, _ or -.")
        if not self.description.strip():
            raise ValueError("tool description must not be empty.")
        if self.parameters.get("type") != "object":
            raise ValueError("tool parameters must be a JSON Schema object.")


@dataclass(frozen=True)
class ToolCall:
    """One tool invocation requested by a model."""

    id: str
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class Usage:
    """Console billing metadata returned with a model response."""

    cost: float | None = None
    list_cost: float | None = None
    billing_source: str | None = None
    estimated: bool = False
    tokens: dict[str, int] = field(default_factory=dict)
    request_id: str | None = None


@dataclass(frozen=True)
class Message:
    """One conversation turn, including tool calls and tool results."""

    role: str
    content: str = ""
    tool_call_id: str | None = None
    tool_name: str | None = None
    tool_calls: tuple[ToolCall, ...] = ()

    def __post_init__(self) -> None:
        if self.role not in {"user", "assistant", "tool"}:
            raise ValueError("message role must be user, assistant, or tool.")
        if self.role == "tool" and not self.tool_call_id:
            raise ValueError("tool messages require a tool_call_id.")


@dataclass(frozen=True)
class ModelResponse:
    """Text, tool calls, and billing usage from one model turn."""

    text: str
    tool_calls: tuple[ToolCall, ...]
    usage: Usage
    model: str
    protocol: str


def _as_number(value: object) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return None


def parse_usage(response: dict[str, Any]) -> Usage:
    """Extract Console billing metadata from a provider-native response."""
    usage = response.get("usage")
    if not isinstance(usage, dict):
        usage = response.get("usageMetadata")
    if not isinstance(usage, dict):
        usage = {}
    opencode = usage.get("opencode")
    if not isinstance(opencode, dict):
        provider_metadata = response.get("providerMetadata")
        if isinstance(provider_metadata, dict):
            opencode = provider_metadata.get("opencode")
    if not isinstance(opencode, dict):
        opencode = {}
    tokens = opencode.get("tokens")
    clean_tokens = (
        {
            key: int(value)
            for key, value in tokens.items()
            if isinstance(key, str)
            and isinstance(value, (int, float))
            and not isinstance(value, bool)
        }
        if isinstance(tokens, dict)
        else {}
    )
    request_id = response.get("id") or response.get("request_id") or opencode.get(
        "request_id"
    )
    metadata = response.get("providerMetadata")
    if isinstance(metadata, dict) and isinstance(metadata.get("opencode"), dict):
        request_id = request_id or metadata["opencode"].get("requestId")
    return Usage(
        cost=_as_number(usage.get("cost")),
        list_cost=_as_number(opencode.get("list_cost")),
        billing_source=(
            opencode.get("billing_source")
            if isinstance(opencode.get("billing_source"), str)
            else None
        ),
        estimated=opencode.get("estimated") is True,
        tokens=clean_tokens,
        request_id=request_id if isinstance(request_id, str) else None,
    )


def aggregate_usage(usages: Iterable[Usage]) -> Usage:
    """Sum reported costs and tokens across turns of one loop."""
    total_cost = 0.0
    total_list_cost = 0.0
    has_cost = False
    has_list_cost = False
    tokens: dict[str, int] = {}
    billing_source: str | None = None
    estimated = False
    request_ids: list[str] = []
    for usage in usages:
        if usage.cost is not None:
            total_cost += usage.cost
            has_cost = True
        if usage.list_cost is not None:
            total_list_cost += usage.list_cost
            has_list_cost = True
        for key, value in usage.tokens.items():
            tokens[key] = tokens.get(key, 0) + value
        billing_source = usage.billing_source or billing_source
        estimated = estimated or usage.estimated
        if usage.request_id:
            request_ids.append(usage.request_id)
    return Usage(
        cost=total_cost if has_cost else None,
        list_cost=total_list_cost if has_list_cost else None,
        billing_source=billing_source,
        estimated=estimated,
        tokens=tokens,
        request_id=request_ids[-1] if request_ids else None,
    )


def build_tool_result(
    call: ToolCall, value: object, *, error: bool = False
) -> Message:
    """Build a bounded tool-result message for the next model turn."""
    if isinstance(value, str):
        text = value
    else:
        try:
            text = json.dumps(value, ensure_ascii=False, default=str)
        except (TypeError, ValueError):
            text = repr(value)
    if len(text) > MAX_TOOL_RESULT_CHARS:
        text = text[:MAX_TOOL_RESULT_CHARS] + "...[truncated]"
    if error:
        text = f"Tool error ({call.name}): {text}"
    return Message(
        role="tool",
        content=text,
        tool_call_id=call.id,
        tool_name=call.name,
    )


class OpenCodeAI:
    """Call OpenCode models with protocol-neutral tools and usage reporting."""

    def __init__(self, client: OpenCodeClient | None = None) -> None:
        self.client = client or OpenCodeClient()

    def resolve_model(
        self, identifier: str | Model, *, allow_paid: bool = False
    ) -> Model:
        """Resolve a model ID against the live catalog and check cost consent."""
        model = (
            identifier
            if isinstance(identifier, Model)
            else self.client.find_model(identifier, allow_paid=allow_paid)
        )
        if not model.is_free and not allow_paid:
            raise OpenCodeError(
                f"{model.qualified_id} is not explicitly marked free; "
                "confirm possible charges with allow_paid=True."
            )
        self.client._check_free_chat_access(model)
        return model

    def generate_text(
        self,
        model: str | Model,
        messages: Iterable[Message],
        *,
        tools: Iterable[ToolSpec] = (),
        allow_paid: bool = False,
        session_id: str | None = None,
    ) -> ModelResponse:
        """Send one conversation turn and return text, tool calls, and usage."""
        selected = self.resolve_model(model, allow_paid=allow_paid)
        history = list(messages)
        if not history:
            raise ValueError("messages must not be empty.")
        specs = list(tools)
        if session_id is not None and not SESSION_ID_PATTERN.fullmatch(session_id):
            raise ValueError("session_id contains unsupported characters.")
        protocol, api = self.client._model_api(selected)
        headers = dict(self.client._protocol_headers(protocol))
        if session_id is not None:
            headers["x-opencode-session"] = session_id
        response = self.client._request_json(
            "POST",
            self.client._model_url(selected, protocol, api),
            self._request_body(selected, protocol, history, specs),
            headers=headers,
        )
        if not isinstance(response, dict):
            raise OpenCodeError("Model response must be a JSON object.")
        return ModelResponse(
            text=self.client._extract_text(response, protocol),
            tool_calls=self._extract_tool_calls(response, protocol),
            usage=parse_usage(response),
            model=selected.qualified_id,
            protocol=protocol,
        )

    @staticmethod
    def _request_body(
        model: Model,
        protocol: str,
        messages: list[Message],
        tools: list[ToolSpec],
    ) -> dict[str, Any]:
        if protocol == "chat-completions":
            body_messages: list[dict[str, Any]] = []
            for item in messages:
                if item.role == "tool":
                    body_messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": item.tool_call_id,
                            "content": item.content,
                        }
                    )
                else:
                    entry: dict[str, Any] = {
                        "role": item.role,
                        "content": item.content or None,
                    }
                    if item.tool_calls:
                        entry["tool_calls"] = [
                            {
                                "id": call.id,
                                "type": "function",
                                "function": {
                                    "name": call.name,
                                    "arguments": json.dumps(call.arguments),
                                },
                            }
                            for call in item.tool_calls
                        ]
                    body_messages.append(entry)
            body: dict[str, Any] = {
                "model": model.model_id,
                "messages": body_messages,
            }
            if tools:
                body["tools"] = [
                    {
                        "type": "function",
                        "function": {
                            "name": spec.name,
                            "description": spec.description,
                            "parameters": spec.parameters,
                        },
                    }
                    for spec in tools
                ]
            return body
        if protocol == "responses":
            input_items: list[dict[str, Any]] = []
            for item in messages:
                if item.role == "tool":
                    input_items.append(
                        {
                            "type": "function_call_output",
                            "call_id": item.tool_call_id,
                            "output": item.content,
                        }
                    )
                    continue
                text_type = "input_text" if item.role == "user" else "output_text"
                if item.content:
                    input_items.append(
                        {
                            "role": item.role,
                            "content": [{"type": text_type, "text": item.content}],
                        }
                    )
                input_items.extend(
                    {
                        "type": "function_call",
                        "call_id": call.id,
                        "name": call.name,
                        "arguments": json.dumps(call.arguments),
                    }
                    for call in item.tool_calls
                )
            body = {"model": model.model_id, "input": input_items}
            if tools:
                body["tools"] = [
                    {
                        "type": "function",
                        "name": spec.name,
                        "description": spec.description,
                        "parameters": spec.parameters,
                    }
                    for spec in tools
                ]
            return body
        if protocol == "messages":
            body_messages = []
            for item in messages:
                if item.role == "tool":
                    body_messages.append(
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "tool_result",
                                    "tool_use_id": item.tool_call_id,
                                    "content": item.content,
                                }
                            ],
                        }
                    )
                    continue
                content: list[dict[str, Any]] = [{"type": "text", "text": item.content}]
                content.extend(
                    {
                        "type": "tool_use",
                        "id": call.id,
                        "name": call.name,
                        "input": call.arguments,
                    }
                    for call in item.tool_calls
                )
                body_messages.append({"role": item.role, "content": content})
            body = {
                "model": model.model_id,
                "max_tokens": 1024,
                "messages": body_messages,
            }
            if tools:
                body["tools"] = [
                    {
                        "name": spec.name,
                        "description": spec.description,
                        "input_schema": spec.parameters,
                    }
                    for spec in tools
                ]
            return body
        if protocol == "generate-content":
            contents: list[dict[str, Any]] = []
            for item in messages:
                role = "model" if item.role == "assistant" else "user"
                if item.role == "tool":
                    contents.append(
                        {
                            "role": "user",
                            "parts": [
                                {
                                    "functionResponse": {
                                        "name": item.tool_name or "",
                                        "response": {"result": item.content},
                                    }
                                }
                            ],
                        }
                    )
                    continue
                parts: list[dict[str, Any]] = [{"text": item.content}]
                parts.extend(
                    {"functionCall": {"name": call.name, "args": call.arguments}}
                    for call in item.tool_calls
                )
                contents.append({"role": role, "parts": parts})
            body = {"contents": contents}
            if tools:
                body["tools"] = [
                    {
                        "functionDeclarations": [
                            {
                                "name": spec.name,
                                "description": spec.description,
                                "parameters": spec.parameters,
                            }
                        ]
                    }
                    for spec in tools
                ]
            return body
        raise OpenCodeError(f"Unsupported model protocol: {protocol}")

    @staticmethod
    def _extract_tool_calls(
        response: dict[str, Any], protocol: str
    ) -> tuple[ToolCall, ...]:
        try:
            if protocol == "chat-completions":
                raw = response["choices"][0]["message"].get("tool_calls") or []
                calls = [
                    ToolCall(
                        id=str(item["id"]),
                        name=str(item["function"]["name"]),
                        arguments=_parse_arguments(item["function"].get("arguments")),
                    )
                    for item in raw
                ]
            elif protocol == "responses":
                calls = [
                    ToolCall(
                        id=str(item["call_id"]),
                        name=str(item["name"]),
                        arguments=_parse_arguments(item.get("arguments")),
                    )
                    for item in response.get("output", [])
                    if isinstance(item, dict) and item.get("type") == "function_call"
                ]
            elif protocol == "messages":
                calls = [
                    ToolCall(
                        id=str(item["id"]),
                        name=str(item["name"]),
                        arguments=_parse_arguments(item.get("input")),
                    )
                    for item in response["content"]
                    if isinstance(item, dict) and item.get("type") == "tool_use"
                ]
            elif protocol == "generate-content":
                parts = response["candidates"][0]["content"]["parts"]
                calls = [
                    ToolCall(
                        id=f"call-{index}",
                        name=str(item["name"]),
                        arguments=_parse_arguments(item.get("args")),
                    )
                    for index, part in enumerate(parts)
                    if isinstance(part, dict)
                    for item in [part.get("functionCall")]
                    if isinstance(item, dict)
                ]
            else:
                raise OpenCodeError(f"Unsupported model protocol: {protocol}")
        except (KeyError, IndexError, TypeError, ValueError) as error:
            raise OpenCodeError(
                "Model response contained invalid tool calls."
            ) from error
        return tuple(calls)


def _parse_arguments(value: object) -> dict[str, Any]:
    if value is None:
        return {}
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        parsed = json.loads(value) if value.strip() else {}
        if isinstance(parsed, dict):
            return parsed
    raise ValueError("tool arguments must be a JSON object.")
