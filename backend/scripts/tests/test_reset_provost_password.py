"""Host CLI resets the provost password without taking it as an argument."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from app.shared.auth.security import hash_password, password_matches
from app.shared.migrate import migrate
from app.shared.testing_env import fixture_password, role_credential


def test_reset_provost_password_bumps_token_and_writes_audit(database_path: Path) -> None:
    from scripts.reset_provost_password import reset_provost_password

    migrate()
    connection = sqlite3.connect(database_path)
    try:
        connection.execute("PRAGMA foreign_keys=ON;")
        user_id = "f66ab000-0000-4000-8000-000000000006"
        old = role_credential("provost-old")
        connection.execute(
            """
            INSERT INTO users (
              id, role, username, full_name, password_hash, status,
              created_at, updated_at, token_version
            ) VALUES (?, 'provost', 'provost.halima', 'Halima Begum', ?, 'active', ?, ?, 3)
            """,
            (user_id, hash_password(old), "2026-11-30T00:00:00Z", "2026-11-30T00:00:00Z"),
        )
        connection.execute(
            "INSERT INTO staff (user_id, job_title) VALUES (?, 'Provost')",
            (user_id,),
        )
        connection.execute(
            """
            INSERT INTO sessions (
              id, user_id, token_hash, created_at, expires_at, revoked_at
            ) VALUES (?, ?, 'hash', ?, ?, NULL)
            """,
            (
                "aaaaaaaa-0000-4000-8000-0000000000a1",
                user_id,
                "2026-11-30T00:00:00Z",
                "2026-12-30T00:00:00Z",
            ),
        )
        connection.commit()
    finally:
        connection.close()

    new_password = fixture_password("provost-new")
    assert reset_provost_password(new_password) == user_id

    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    try:
        row = connection.execute(
            "SELECT password_hash, token_version FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        assert row["token_version"] == 4
        assert password_matches(row["password_hash"], new_password)
        assert not password_matches(row["password_hash"], old)
        live = connection.execute(
            "SELECT COUNT(*) AS n FROM sessions WHERE user_id = ? AND revoked_at IS NULL",
            (user_id,),
        ).fetchone()["n"]
        assert live == 0
        audit = connection.execute(
            """
            SELECT action, entity_id FROM audit_log
            WHERE action = 'user.password_reset' AND entity_id = ?
            """,
            (user_id,),
        ).fetchone()
        assert audit is not None
    finally:
        connection.close()


def test_reset_provost_password_refuses_cli_password_flag() -> None:
    from scripts.reset_provost_password import reject_password_flag

    with pytest.raises(SystemExit):
        reject_password_flag(["--password", "nope"])
