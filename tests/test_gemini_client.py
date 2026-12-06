"""Checks the request the SDK sends to the Interactions API, using a local fake
server. This proves our request shape and response parsing against the SDK,
NOT that the real Gemini service accepts it (that needs a live key)."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from kvsarthi.gemini_client import GeminiClient, GeminiUnavailable, build_input


def make_server(reply_text="Lunch is at 11:00 AM.", status=200):
    seen = []

    class H(BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802 (name required by http.server)
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            seen.append((self.path, dict(self.headers), body))
            payload = {
                "id": "int_1", "status": "completed", "model": body.get("model"),
                "steps": [{"type": "model_output",
                           "content": [{"type": "text", "text": reply_text}]}],
            }
            data = json.dumps(payload).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, seen


def test_request_shape_and_parsing():
    srv, seen = make_server()
    try:
        g = GeminiClient(api_key="k", model="gemini-3.1-flash-lite",
                         base_url=f"http://127.0.0.1:{srv.server_port}")
        out = g.ask("when is lunch?", [("user", "hi"), ("assistant", "hello")],
                    "FACTS HERE", "class 12")
    finally:
        srv.shutdown()
    assert out == "Lunch is at 11:00 AM."
    path, headers, body = seen[0]
    assert "interactions" in path
    assert body["model"] == "gemini-3.1-flash-lite"
    assert body["store"] is False
    assert "FACTS HERE" in body["system_instruction"] and "class 12" in body["system_instruction"]
    assert body["generation_config"] == {"thinking_level": "low"}
    assert "temperature" not in json.dumps(body)
    assert "Student: hi" in body["input"] and body["input"].endswith("when is lunch?")
    # answer in the language of the newest message, not of earlier ones
    assert "NEWEST message" in body["system_instruction"]
    assert "language of THIS message" in body["input"]


def test_empty_reply_raises():
    srv, _ = make_server(reply_text="   ")
    try:
        g = GeminiClient(api_key="k", base_url=f"http://127.0.0.1:{srv.server_port}")
        with pytest.raises(GeminiUnavailable):
            g.ask("hi", [], "f", "")
    finally:
        srv.shutdown()


def test_server_error_raises_unavailable_after_one_retry():
    srv, seen = make_server(status=500)
    try:
        g = GeminiClient(api_key="k", base_url=f"http://127.0.0.1:{srv.server_port}")
        with pytest.raises(GeminiUnavailable):
            g.ask("hi", [], "f", "")
    finally:
        srv.shutdown()
    assert len(seen) == 2          # 5xx may be temporary: tried twice, not more


def test_bad_request_or_key_is_not_retried():
    srv, seen = make_server(status=403)
    try:
        g = GeminiClient(api_key="wrong", base_url=f"http://127.0.0.1:{srv.server_port}")
        with pytest.raises(GeminiUnavailable):
            g.ask("hi", [], "f", "")
    finally:
        srv.shutdown()
    assert len(seen) == 1          # 4xx will not change on a retry: go offline at once


def test_build_input_without_history():
    assert build_input("hello", []) == "hello"
