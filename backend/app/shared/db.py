"""Database connection for one request.

The success response is sent only after this transaction commits. FastAPI runs
the code after `yield` once the response has already started, so a failed
commit there cannot change the status line.
"""

from __future__ import annotations

import http.client
import json
import os
import sqlite3
from collections.abc import Iterator
from typing import Any
from urllib.parse import urlparse

import turso_serverless
from turso_serverless.session import ProtocolError
from fastapi import Request

from app.shared.config import Settings, get_settings, is_hosted

# Plain SQLite (laptop) and Turso (Render) raise different error classes,
# and Turso's are not subclasses of sqlite3's. Catch these tuples, never one class.
INTEGRITY_ERRORS = (sqlite3.IntegrityError, turso_serverless.IntegrityError)
DB_ERRORS = (
    sqlite3.OperationalError,
    sqlite3.DatabaseError,
    turso_serverless.OperationalError,
    turso_serverless.DatabaseError,
)


def _named_row(cursor: object, row: object) -> object:
    """Turso already built a name-and-index row. Keep it."""
    return row


def _connect_turso(settings: Settings) -> Any:
    if os.environ.get("DATABASE_PATH", "").strip():
        raise RuntimeError(
            "DATABASE_PATH is set, but production keeps the hall database on "
            "Turso and does not open a database file. Remove DATABASE_PATH."
        )
    url = settings.turso_database_url.strip()
    token = settings.turso_auth_token.strip()
    if not url or not token:
        raise RuntimeError(
            "Production keeps the hall database on Turso. "
            "Set TURSO_DATABASE_URL and TURSO_AUTH_TOKEN. "
            "Refusing to open a database file."
        )
    if url.lower().startswith(("file:", "sqlite:")) or "://" not in url:
        raise RuntimeError(
            "TURSO_DATABASE_URL must be a Turso URL. Refusing to open a database file."
        )
    connection = turso_serverless.connect(url, auth_token=token)
    _install_turso_timeout(connection, settings.turso_timeout_seconds)
    connection.row_factory = _named_row
    connection.execute("PRAGMA foreign_keys=ON;")
    return connection


def _install_turso_timeout(connection: Any, seconds: float) -> None:
    """The Turso client posts with urlopen and does not take a timeout.

    The replacement keeps one connection per session, so the statements of
    one request share a single TLS handshake instead of paying one per
    statement. The connection is dropped on any error and when the server
    closes it, and a failed request is never retried: the caller sees the
    same ProtocolError the urlopen version raised. One session belongs to
    one request, so the connection is never shared across threads.
    """
    session = getattr(connection, "_session", None)
    if session is None or not hasattr(session, "_post"):
        return
    state: dict[str, Any] = {"connection": None, "base_url": None}

    def _close() -> None:
        conn = state["connection"]
        state["connection"] = None
        state["base_url"] = None
        if conn is not None:
            conn.close()

    def _connection_for() -> http.client.HTTPConnection:
        if state["connection"] is None or state["base_url"] != session._base_url:
            _close()
            parsed = urlparse(session._base_url)
            host = parsed.hostname or ""
            if parsed.scheme == "https":
                state["connection"] = http.client.HTTPSConnection(
                    host, parsed.port, timeout=seconds
                )
            else:
                state["connection"] = http.client.HTTPConnection(
                    host, parsed.port, timeout=seconds
                )
            state["base_url"] = session._base_url
        return state["connection"]

    def _post(path: str, body: dict) -> bytes:
        url = f"{session._base_url}{path}"
        data = json.dumps(body, allow_nan=False).encode("utf-8")
        target = urlparse(url).path or "/"
        conn = _connection_for()
        try:
            conn.request("POST", target, body=data, headers=session._headers())
        except (http.client.HTTPException, OSError, TimeoutError) as exc:
            _close()
            session._reset_stream()
            raise ProtocolError(f"request to {url} failed: {exc}") from None
        try:
            response = conn.getresponse()
            raw = response.read()
        except (http.client.HTTPException, OSError, TimeoutError) as exc:
            _close()
            session._reset_stream()
            raise ProtocolError(f"request to {url} failed: {exc!r}") from None
        if response.will_close:
            _close()
        if response.status != 200:
            _close()
            session._reset_stream()
            message = None
            try:
                parsed = json.loads(raw.decode("utf-8", errors="replace"))
                if isinstance(parsed, dict):
                    for key in ("error", "message"):
                        if isinstance(parsed.get(key), str):
                            message = parsed[key]
                            break
            except ValueError:
                pass
            if message is not None:
                raise ProtocolError(f"HTTP status {response.status}: {message}") from None
            raise ProtocolError(f"HTTP status {response.status}") from None
        return raw

    session._post = _post


def create_connection() -> Any:
    settings = get_settings()
    if is_hosted():
        return _connect_turso(settings)
    settings.database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(
        settings.database_path,
        timeout=settings.sqlite_busy_timeout_ms / 1000,
        check_same_thread=False,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL;")
    connection.execute("PRAGMA foreign_keys=ON;")
    connection.execute("PRAGMA synchronous=NORMAL;")
    connection.execute("PRAGMA temp_store=MEMORY;")
    connection.execute("PRAGMA cache_size=-16000;")
    return connection


def commit_request(scope: dict[str, Any]) -> None:
    """Commit the open request transaction before the status line is sent."""
    state = scope.get("state")
    connection = state.get("hall_connection") if isinstance(state, dict) else None
    if connection is not None:
        connection.commit()


def get_connection(request: Request) -> Iterator[sqlite3.Connection]:
    connection = create_connection()
    request.state.hall_connection = connection
    try:
        yield connection
    except Exception:
        connection.rollback()
        raise
    finally:
        request.state.hall_connection = None
        connection.close()


def hall_settings(connection: sqlite3.Connection) -> sqlite3.Row:
    """The one settings row. Migration 0001 seeds it and a trigger keeps it."""
    return connection.execute("SELECT * FROM hall_settings WHERE id = 'hall'").fetchone()
