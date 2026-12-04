"""Turso keep-alive: the queries of one request share one TLS connection.

The Turso client posts with urlopen, which opens a fresh TCP and TLS
connection per statement. The timeout patch in app.shared.db replaces the
post, and the replacement keeps one connection per session, so a home load
pays one handshake instead of one per query. A failed request is never
retried and the connection is dropped, so the caller sees the same
ProtocolError the urlopen version raised.
"""

from __future__ import annotations

import http.server
import json
import threading
from types import SimpleNamespace

import pytest
from turso_serverless.session import ProtocolError, Session

from app.shared.db import _install_turso_timeout


class _CountingHandler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args) -> None:
        pass

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        self.rfile.read(length)
        server = self.server
        if server.fail_next:
            server.fail_next = False
            body = json.dumps({"error": "boom"}).encode("utf-8")
            self.send_response(500)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        body = b'{"ok":true}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        if server.close_next:
            server.close_next = False
            self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)


class _CountingServer(http.server.ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address) -> None:
        super().__init__(address, _CountingHandler)
        self.accepted: list = []
        self.fail_next = False
        self.close_next = False

    def get_request(self):
        sock, addr = super().get_request()
        self.accepted.append(sock)
        return sock, addr


@pytest.fixture()
def server():
    httpd = _CountingServer(("127.0.0.1", 0))
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    try:
        yield httpd
    finally:
        httpd.shutdown()
        httpd.server_close()


def _patched_session(server) -> Session:
    port = server.server_address[1]
    session = Session(f"http://127.0.0.1:{port}")
    _install_turso_timeout(SimpleNamespace(_session=session), 5.0)
    return session


def test_two_posts_share_one_connection(server) -> None:
    session = _patched_session(server)
    assert session._post("/v3/cursor", {"baton": None}) == b'{"ok":true}'
    assert session._post("/v3/cursor", {"baton": None}) == b'{"ok":true}'
    assert len(server.accepted) == 1


def test_http_error_keeps_the_old_message_and_drops_the_connection(server) -> None:
    session = _patched_session(server)
    assert session._post("/v3/cursor", {"baton": None}) == b'{"ok":true}'
    server.fail_next = True
    with pytest.raises(ProtocolError, match="HTTP status 500: boom"):
        session._post("/v3/cursor", {"baton": None})
    assert session._baton is None
    assert session._post("/v3/cursor", {"baton": None}) == b'{"ok":true}'
    assert len(server.accepted) == 2


def test_server_close_is_followed_by_a_new_connection(server) -> None:
    session = _patched_session(server)
    server.close_next = True
    assert session._post("/v3/cursor", {"baton": None}) == b'{"ok":true}'
    assert session._post("/v3/cursor", {"baton": None}) == b'{"ok":true}'
    assert len(server.accepted) == 2


def test_connection_failure_keeps_the_old_message(server) -> None:
    port = server.server_address[1]
    session = Session(f"http://127.0.0.1:{port}")
    _install_turso_timeout(SimpleNamespace(_session=session), 5.0)
    server.shutdown()
    server.server_close()
    with pytest.raises(ProtocolError) as excinfo:
        session._post("/v3/cursor", {"baton": None})
    assert str(excinfo.value).startswith(
        f"request to http://127.0.0.1:{port}/v3/cursor failed: "
    )
    assert session._baton is None
