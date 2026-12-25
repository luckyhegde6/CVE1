"""Loopback API authentication, origin, UI, and health tests."""

import base64
import http.client
import json
import threading
import time

import cv2
import numpy as np

from cve1.local_api import LocalToolServer
from cve1.orchestration import OrchestrationHarness


def request(server, path, *, token=None, origin=None, host=None):
    connection = http.client.HTTPConnection("127.0.0.1", server.port, timeout=2)
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if origin:
        headers["Origin"] = origin
    if host:
        headers["Host"] = host
    connection.request("GET", path, headers=headers)
    response = connection.getresponse()
    body = response.read()
    headers = dict(response.getheaders())
    connection.close()
    return response.status, headers, body


def make_server():
    harness = OrchestrationHarness(max_workers=1, queue_capacity=1)
    server = LocalToolServer(port=0, harness=harness)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    for _ in range(100):
        try:
            status, _, _ = request(server, "/")
            if status == 200:
                break
        except OSError:
            time.sleep(0.01)
    return server, harness, thread


def test_ui_has_ephemeral_token_and_security_headers():
    server, harness, thread = make_server()
    try:
        status, headers, body = request(server, "/")
        assert status == 200
        assert server.token.encode() in body
        assert headers["X-Frame-Options"] == "DENY"
        assert headers["Cache-Control"] == "no-store"
        assert "your-local-session-token" not in body.decode()
    finally:
        server.close()
        thread.join(timeout=2)
        harness.shutdown()


def test_api_requires_bearer_token_and_valid_same_origin():
    server, harness, thread = make_server()
    try:
        status, _, _ = request(server, "/api/health")
        assert status == 401

        status, _, body = request(
            server,
            "/api/health",
            token=server.token,
            origin="https://attacker.example",
        )
        assert status == 403

        status, _, body = request(
            server,
            "/api/health",
            token=server.token,
            origin=server.origin,
        )
        assert status == 200
        health = json.loads(body)
        assert health["max_workers"] == 1
        assert health["queue_capacity"] == 1
    finally:
        server.close()
        thread.join(timeout=2)
        harness.shutdown()


def test_local_image_tool_runs_through_authenticated_api():
    server, harness, thread = make_server()
    try:
        image = np.zeros((20, 30, 3), dtype=np.uint8)
        success, buffer = cv2.imencode(".png", image)
        assert success
        payload = json.dumps(
            {
                "media_type": "image",
                "operation": "resize",
                "filename": "sample.png",
                "content_base64": base64.b64encode(buffer.tobytes()).decode("ascii"),
                "options": {"width": 12, "height": 12, "keep_aspect": True},
            }
        )
        connection = http.client.HTTPConnection(
            "127.0.0.1", server.port, timeout=2
        )
        connection.request(
            "POST",
            "/api/tools",
            body=payload,
            headers={
                "Authorization": f"Bearer {server.token}",
                "Origin": server.origin,
                "Content-Type": "application/json",
            },
        )
        response = connection.getresponse()
        result = json.loads(response.read())
        connection.close()

        assert response.status == 200
        decoded = cv2.imdecode(
            np.frombuffer(base64.b64decode(result["content_base64"]), np.uint8),
            cv2.IMREAD_COLOR,
        )
        assert decoded.shape == (8, 12, 3)
    finally:
        server.close()
        thread.join(timeout=2)
        harness.shutdown()


def test_server_refuses_non_loopback_bind():
    try:
        LocalToolServer(host="192.0.2.1")
    except ValueError as error:
        assert "loopback" in str(error)
    else:
        raise AssertionError("non-loopback host was accepted")


def test_non_ascii_headers_and_invalid_host_return_http_errors():
    server, harness, thread = make_server()
    try:
        status, _, _ = request(
            server, "/api/health", token=server.token, host="attacker.example"
        )
        assert status == 403
        status, _, _ = request(
            server, "/api/health", token=server.token, origin="http://\xe9vil.example"
        )
        assert status == 403
        status, _, _ = request(server, "/api/health", token="\xff")
        assert status == 401
        status, _, _ = request(server, "/api/health", token=server.token)
        assert status == 200
    finally:
        server.close()
        thread.join(timeout=2)
        harness.shutdown()


def test_opencv_error_returns_json_bad_request(monkeypatch):
    def broken_transform(*args, **kwargs):
        raise cv2.error("forced encoder failure")

    monkeypatch.setattr("cve1.local_api.execute_media_tool", broken_transform)
    server, harness, thread = make_server()
    try:
        connection = http.client.HTTPConnection(
            "127.0.0.1", server.port, timeout=2
        )
        connection.request(
            "POST",
            "/api/tools",
            body=b'{"media_type":"image"}',
            headers={
                "Authorization": f"Bearer {server.token}",
                "Content-Type": "application/json",
            },
        )
        response = connection.getresponse()
        body = json.loads(response.read())
        connection.close()
        assert response.status == 400
        assert "error" in body
        assert body["error"]
    finally:
        server.close()
        thread.join(timeout=2)
        harness.shutdown()
