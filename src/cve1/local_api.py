"""Authenticated loopback API and browser UI for local media tools."""

from __future__ import annotations

import hmac
import json
import os
import secrets
import threading
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import ip_address
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import cv2

from cve1.media_tools import (
    MAX_VIDEO_BYTES,
    LocalModelAdapter,
    MediaToolError,
    ModelServiceUnavailable,
    execute_media_tool,
)
from cve1.opencode import OpenCodeClient, OpenCodeError
from cve1.orchestration import (
    CircuitOpenError,
    HarnessClosedError,
    OrchestrationHarness,
    OverloadedError,
    TaskContext,
)

MAX_JSON_BYTES = int(MAX_VIDEO_BYTES * 4 / 3) + 2 * 1024 * 1024


class _BoundedThreadingHTTPServer(ThreadingHTTPServer):
    request_queue_size = 16
    daemon_threads = True
    block_on_close = False

    def __init__(self, address, handler, *, max_connections: int) -> None:
        super().__init__(address, handler)
        self._connection_slots = threading.BoundedSemaphore(max_connections)

    def process_request(self, request, client_address) -> None:
        if not self._connection_slots.acquire(blocking=False):
            body = b'{"error":"Local media service is overloaded."}'
            try:
                request.sendall(
                    b"HTTP/1.1 503 Service Unavailable\r\n"
                    b"Content-Type: application/json; charset=utf-8\r\n"
                    b"Connection: close\r\n"
                    + f"Content-Length: {len(body)}\r\n\r\n".encode("ascii")
                    + body
                )
            finally:
                self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self._connection_slots.release()
            raise

    def process_request_thread(self, request, client_address) -> None:
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._connection_slots.release()


class LocalToolServer:
    """Serve a same-origin UI and bounded local media-tool API."""

    def __init__(
        self,
        *,
        host: str = "127.0.0.1",
        port: int = 8765,
        harness: OrchestrationHarness | None = None,
        opencode: OpenCodeClient | None = None,
        local_models: LocalModelAdapter | None = None,
    ) -> None:
        try:
            address = ip_address(host)
        except ValueError as error:
            raise ValueError(
                "Local media server host must be an IP loopback address."
            ) from error
        if str(address) != "127.0.0.1":
            raise ValueError("Local media server must bind to IPv4 loopback 127.0.0.1.")
        if not 0 <= port <= 65535:
            raise ValueError("port must be between 0 and 65535.")
        self.harness = harness or OrchestrationHarness()
        self.opencode = opencode or OpenCodeClient()
        self.local_models = local_models or LocalModelAdapter(
            os.getenv("CVE1_MEDIA_MODEL_URL")
        )
        self.token = secrets.token_urlsafe(32)
        self._owns_harness = harness is None
        self._server = _BoundedThreadingHTTPServer(
            (str(address), port),
            self._handler_type(),
            max_connections=self.harness.max_workers + self.harness.queue_capacity,
        )
        self.origin = f"http://{host}:{self._server.server_port}"
        self.port = self._server.server_port
        self._is_serving = False

    def _handler_type(self) -> type[BaseHTTPRequestHandler]:
        parent = self

        class Handler(BaseHTTPRequestHandler):
            server_version = "CVE1LocalTools/1"
            sys_version = ""

            def setup(self) -> None:
                super().setup()
                self.connection.settimeout(10)

            def do_GET(self) -> None:
                if not self._valid_host_origin():
                    self._json(403, {"error": "Invalid local request origin."})
                    return
                path = urlsplit(self.path).path
                if path == "/":
                    self._serve_ui()
                    return
                if not self._authorized():
                    self._json(
                        401, {"error": "Missing or invalid local session token."}
                    )
                    return
                if path == "/api/health":
                    self._json(200, _health_payload(parent.harness.health()))
                    return
                if path == "/api/models":
                    try:
                        models = parent.harness.run(
                            "opencode-model-catalog",
                            parent.opencode.list_models,
                            retry_safe=True,
                            context=TaskContext(),
                        )
                    except (OpenCodeError, CircuitOpenError, OverloadedError) as error:
                        self._json(502, {"error": str(error)})
                        return
                    self._json(
                        200,
                        {
                            "models": [
                                {
                                    "id": model.qualified_id,
                                    "name": model.name,
                                    "free": model.is_free,
                                    "input": model.input_modalities,
                                    "output": model.output_modalities,
                                }
                                for model in models
                            ]
                        },
                    )
                    return
                self._json(404, {"error": "Unknown local API route."})

            def do_POST(self) -> None:
                if not self._valid_host_origin():
                    self._json(403, {"error": "Invalid local request origin."})
                    return
                if not self._authorized():
                    self._json(
                        401, {"error": "Missing or invalid local session token."}
                    )
                    return
                if urlsplit(self.path).path != "/api/tools":
                    self._json(404, {"error": "Unknown local API route."})
                    return
                try:
                    request = self._read_json()
                    operation = request.get("operation")
                    service = (
                        "media-analysis"
                        if operation in {"tagify", "classify", "extract-date"}
                        else "local-model-adapter"
                        if operation in {"deblur", "mask"}
                        else "local-cv-transform"
                    )
                    result = parent.harness.run(
                        service,
                        lambda: execute_media_tool(
                            request,
                            opencode=parent.opencode,
                            local_models=parent.local_models,
                        ),
                        retry_safe=False,
                        context=TaskContext(),
                    )
                except OverloadedError as error:
                    self._json(429, {"error": str(error)})
                    return
                except CircuitOpenError as error:
                    self._json(503, {"error": str(error)})
                    return
                except ModelServiceUnavailable as error:
                    self._json(
                        503,
                        {"error": str(error), "code": "model_adapter_missing"},
                    )
                    return
                except MediaToolError as error:
                    self._json(502, {"error": str(error)})
                    return
                except (OpenCodeError, OSError) as error:
                    self._json(502, {"error": str(error)})
                    return
                except (
                    ValueError,
                    TypeError,
                    cv2.error,
                    json.JSONDecodeError,
                ) as error:
                    self._json(400, {"error": str(error)})
                    return
                except HarnessClosedError as error:
                    self._json(503, {"error": str(error)})
                    return
                self._json(200, result)

            def _valid_host_origin(self) -> bool:
                expected_host = f"127.0.0.1:{parent.port}"
                if self.headers.get("Host") != expected_host:
                    return False
                origin = self.headers.get("Origin")
                return origin is None or _safe_equals(origin, parent.origin)

            def _authorized(self) -> bool:
                authorization = self.headers.get("Authorization", "")
                prefix = "Bearer "
                if not authorization.startswith(prefix):
                    return False
                return _safe_equals(authorization[len(prefix) :], parent.token)

            def _read_json(self) -> dict[str, Any]:
                if self.headers.get_content_type() != "application/json":
                    raise ValueError("Content-Type must be application/json.")
                raw_length = self.headers.get("Content-Length")
                if raw_length is None:
                    raise ValueError("Content-Length is required.")
                try:
                    length = int(raw_length)
                except ValueError as error:
                    raise ValueError("Content-Length must be an integer.") from error
                if length < 0 or length > MAX_JSON_BYTES:
                    raise ValueError(f"Request body exceeds {MAX_JSON_BYTES} bytes.")
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict):
                    raise ValueError("Request JSON must be an object.")
                return payload

            def _serve_ui(self) -> None:
                document = (
                    Path(__file__)
                    .with_name("local_tools.html")
                    .read_text(encoding="utf-8")
                    .replace("your-local-session-token", parent.token)
                )
                body = document.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self._security_headers()
                self.end_headers()
                self.wfile.write(body)

            def _json(self, status: int, payload: dict[str, Any]) -> None:
                body = json.dumps(payload).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self._security_headers()
                self.end_headers()
                self.wfile.write(body)

            def _security_headers(self) -> None:
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "DENY")
                self.send_header(
                    "Content-Security-Policy",
                    "default-src 'self'; img-src 'self' blob: data:; "
                    "media-src blob:; connect-src 'self'; "
                    "style-src 'self' 'unsafe-inline'; "
                    "script-src 'self' 'unsafe-inline'; base-uri 'none'; "
                    "form-action 'self'; frame-ancestors 'none'",
                )

            def log_message(self, format_string: str, *args: object) -> None:
                print(f"local-api {self.address_string()} {format_string % args}")

        return Handler

    def serve_forever(self) -> None:
        """Run until interrupted or shut down."""
        self._is_serving = True
        try:
            self._server.serve_forever()
        finally:
            self._is_serving = False
            self.close()

    def close(self) -> None:
        """Stop the HTTP listener and close an internally owned harness."""
        if self._is_serving:
            self._server.shutdown()
        self._server.server_close()
        if self._owns_harness:
            self.harness.shutdown()

    def __enter__(self) -> LocalToolServer:
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()


def _safe_equals(actual: str, expected: str) -> bool:
    try:
        return hmac.compare_digest(actual, expected)
    except TypeError:
        return False


def _health_payload(snapshot) -> dict[str, Any]:
    result = asdict(snapshot)
    result["recent_events"] = [
        asdict(event) for event in snapshot.recent_events
    ]
    return result
