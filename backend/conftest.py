"""Shared pytest hooks for the hall API checks."""

from __future__ import annotations

import inspect
import os
import re
import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest

from app.shared.auth.rate_limit import (
    login_limiter,
    options_limiter,
    refresh_limiter,
    username_login_limiter,
)
from app.shared.testing_env import signing_key_for_tests

# Never let a laptop or CI DSN send pytest traffic to the real Sentry project.
os.environ["SENTRY_DSN"] = ""

# Fixture residents are inserted with SQL and stand for people already in the hall.
# Signup and office create go through the API and must stay without a document
# until a test uploads one. Those two writers are skipped here.
_APP_RESIDENT_INSERTS = (
    "/app/shared/auth/routes.py",
    "/app/staff/office/residents_routes.py",
)
_APP_GUEST_STAY_INSERTS = ("/app/residents/guests/routes.py",)
_FIXTURE_JPEG = b"\xff\xd8\xff\xd9"


def _skip_fixture_identity_document() -> bool:
    for frame in inspect.stack():
        filename = frame.filename.replace("\\", "/")
        if filename.endswith(_APP_RESIDENT_INSERTS):
            return True
    return False


def _skip_fixture_guest_identity() -> bool:
    for frame in inspect.stack():
        filename = frame.filename.replace("\\", "/")
        if filename.endswith(_APP_GUEST_STAY_INSERTS):
            return True
    return False


# Every SQL statement the hall runs through a test connection, in order.
# PRAGMA statements are connection setup, not hall queries, so they are left
# out. The fixture identity grant uses the raw connection, so it is left out
# too. A budget test resets this log just before the request it measures,
# then reads what the request ran. The log is how an endpoint proves it does
# not run one query per row, load a whole table to filter it in Python, or
# read without a LIMIT.
_QUERY_LOG: list[str] = []


def _record_query(sql: object) -> None:
    if not isinstance(sql, str):
        return
    if sql.strip().lower().startswith("pragma"):
        return
    _QUERY_LOG.append(sql)


class QueryLog:
    """The SQL a request ran, for a query-budget check.

    A test resets the log just before the call it measures, then reads the
    statements the call ran. ``count`` is the number of round trips the call
    made; ``statements`` is the SQL itself, for asserting a filter or a LIMIT
    is in the query rather than in Python.
    """

    def reset(self) -> None:
        del _QUERY_LOG[:]

    @property
    def count(self) -> int:
        return len(_QUERY_LOG)

    @property
    def statements(self) -> list[str]:
        return list(_QUERY_LOG)


@pytest.fixture
def query_log() -> Iterator[QueryLog]:
    log = QueryLog()
    log.reset()
    yield log
    log.reset()


class _FixtureConnection:
    """Test connections grant an identity document after a fixture resident insert.

    sqlite3.Connection.execute is read-only, so the grant sits on this wrapper.
    Signup and office create are skipped by caller, and stay without a file.
    """

    def __init__(self, inner: sqlite3.Connection) -> None:
        object.__setattr__(self, "_inner", inner)

    def __setattr__(self, name: str, value: object) -> None:
        setattr(self._inner, name, value)

    def __getattr__(self, name: str):
        return getattr(self._inner, name)

    def __enter__(self) -> _FixtureConnection:
        self._inner.__enter__()
        return self

    def __exit__(self, exc_type, exc, tb) -> object:
        return self._inner.__exit__(exc_type, exc, tb)

    def execute(self, sql, parameters=(), /):
        _record_query(sql)
        cursor = self._inner.execute(sql, parameters)
        self._grant_after_insert(sql, [parameters] if parameters else [])
        return cursor

    def executemany(self, sql, seq_of_parameters, /):
        _record_query(sql)
        rows = list(seq_of_parameters)
        cursor = self._inner.executemany(sql, rows)
        self._grant_after_insert(sql, rows)
        return cursor

    def _grant_after_insert(self, sql, rows) -> None:
        if not isinstance(sql, str):
            return
        lowered = sql.lower()
        if "insert into residents" in lowered:
            _grant_fixture_identity_documents(self._inner)
        if re.search(r"insert into guest_stays\b", lowered):
            stay_ids = [row[0] for row in rows if row]
            _grant_fixture_guest_identity(self._inner, stay_ids)


def _grant_fixture_identity_documents(connection: sqlite3.Connection) -> None:
    if _skip_fixture_identity_document():
        return
    ready = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'resident_identity_documents'",
    ).fetchone()
    if ready is None:
        return
    missing = connection.execute(
        """
        SELECT user_id, created_at
        FROM residents
        WHERE NOT EXISTS (
          SELECT 1 FROM resident_identity_documents
          WHERE resident_user_id = residents.user_id
        )
        """,
    ).fetchall()
    for user_id, created_at in missing:
        connection.execute(
            """
            INSERT INTO resident_identity_documents (resident_user_id, content, size_bytes)
            VALUES (?, ?, ?)
            """,
            (user_id, _FIXTURE_JPEG, len(_FIXTURE_JPEG)),
        )
        connection.execute(
            """
            UPDATE residents
            SET
              identity_document_kind = 'student_id',
              identity_document_note = NULL,
              identity_document_original_name = 'student-id.jpg',
              identity_document_content_type = 'image/jpeg',
              identity_document_uploaded_at = ?,
              identity_document_uploaded_by = ?
            WHERE user_id = ?
            """,
            (created_at, user_id, user_id),
        )


def _grant_fixture_guest_identity(connection: sqlite3.Connection, stay_ids: list) -> None:
    """SQL-seeded stays stand for requests that already have a guest identity file.

    The apply route inserts the stay before the phone uploads, so that insert
    is skipped and stays without a document. Only the rows just inserted are
    granted, so a later seed does not fill a stay the phone has not finished.
    """
    if not stay_ids or _skip_fixture_guest_identity():
        return
    ready = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'guest_stay_identity_documents'",
    ).fetchone()
    if ready is None:
        return
    missing = []
    for stay_id in stay_ids:
        row = connection.execute(
            """
            SELECT host_resident_id, created_at
            FROM guest_stays
            WHERE id = ?
              AND NOT EXISTS (
                SELECT 1 FROM guest_stay_identity_documents
                WHERE guest_stay_id = guest_stays.id
              )
            """,
            (stay_id,),
        ).fetchone()
        if row is not None:
            missing.append((stay_id, row[0], row[1]))
    for stay_id, host_id, created_at in missing:
        connection.execute(
            """
            INSERT INTO guest_stay_identity_documents (guest_stay_id, content, size_bytes)
            VALUES (?, ?, ?)
            """,
            (stay_id, _FIXTURE_JPEG, len(_FIXTURE_JPEG)),
        )
        connection.execute(
            """
            UPDATE guest_stays
            SET
              guest_identity_kind = 'passport',
              guest_identity_note = NULL,
              guest_identity_original_name = 'passport.jpg',
              guest_identity_content_type = 'image/jpeg',
              guest_identity_uploaded_at = ?,
              guest_identity_uploaded_by = ?
            WHERE id = ?
            """,
            (created_at, host_id, stay_id),
        )


_original_connect = sqlite3.connect


def _connect(*args, **kwargs):
    return _FixtureConnection(_original_connect(*args, **kwargs))


sqlite3.connect = _connect  # type: ignore[assignment]


@pytest.fixture(autouse=True)
def _reset_auth_rate_limiters() -> None:
    login_limiter.reset()
    username_login_limiter.reset()
    options_limiter.reset()
    refresh_limiter.reset()
    yield
    login_limiter.reset()
    username_login_limiter.reset()
    options_limiter.reset()
    refresh_limiter.reset()


@pytest.fixture(autouse=True)
def _clear_sentry_dsn(monkeypatch: pytest.MonkeyPatch) -> None:
    """Force every test process to keep Sentry off, even if a DSN is in the environment."""
    monkeypatch.setenv("SENTRY_DSN", "")
    os.environ["SENTRY_DSN"] = ""
    from app.shared.config import get_settings

    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def database_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    path = tmp_path / "hostel.db"
    monkeypatch.setenv("DATABASE_PATH", str(path))
    monkeypatch.setenv("ENVIRONMENT", "development")
    monkeypatch.setenv("SMS_DRIVER", "mock")
    monkeypatch.setenv("APP_SECRET_KEY", signing_key_for_tests())
    monkeypatch.setenv("SENTRY_DSN", "")
    from app.shared.config import get_settings

    get_settings.cache_clear()
    yield path
    get_settings.cache_clear()
