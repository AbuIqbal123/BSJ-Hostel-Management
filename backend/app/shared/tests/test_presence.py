"""Presence moves go through one compare-and-set writer."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from app.shared.auth.security import hash_password
from app.shared.migrate import migrate
from app.shared.presence import PresenceRefused, move_presence
from app.shared.testing_env import fixture_password


def test_presence_writer_moves_inside_to_outside(database_path: Path) -> None:
    migrate()
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA foreign_keys=ON;")
        user_id = "a11ce000-0000-4000-8000-000000000001"
        room_id = connection.execute(
            "SELECT id FROM rooms WHERE is_active = 1 LIMIT 1"
        ).fetchone()["id"]
        connection.execute(
            """
            INSERT INTO users (
              id, role, username, full_name, password_hash, status, created_at, updated_at
            ) VALUES (?, 'resident', '24-GLLB-001', 'Presence', ?, 'active', ?, ?)
            """,
            (
                user_id,
                hash_password(fixture_password("presence")),
                "2026-11-30T00:00:00Z",
                "2026-11-30T00:00:00Z",
            ),
        )
        connection.execute(
            """
            INSERT INTO residents (
              user_id, enrolment_number, course, room_id, guardian_name, guardian_phone,
              qr_token, presence, created_at, updated_at
            ) VALUES (?, '24-GLLB-001', NULL, ?, 'G', '+919876543210', 'bsj:v1:presence', 'inside', ?, ?)
            """,
            (user_id, room_id, "2026-11-30T00:00:00Z", "2026-11-30T00:00:00Z"),
        )
        connection.commit()
        moved = move_presence(
            connection,
            user_id=user_id,
            from_presence="inside",
            to_presence="outside",
            updated_at="2026-11-30T12:00:00Z",
        )
        assert len(moved) == 1
        assert moved[0]["presence"] == "outside"
        with pytest.raises(PresenceRefused):
            move_presence(
                connection,
                user_id=user_id,
                from_presence="inside",
                to_presence="away",
                updated_at="2026-11-30T12:01:00Z",
            )
        # Already outside: compare-and-set from inside matches zero rows.
        again = move_presence(
            connection,
            user_id=user_id,
            from_presence="inside",
            to_presence="outside",
            updated_at="2026-11-30T12:02:00Z",
        )
        assert again == []
        confirmed = move_presence(
            connection,
            user_id=user_id,
            from_presence="outside",
            to_presence="outside",
            updated_at="2026-11-30T12:03:00Z",
        )
        assert len(confirmed) == 1
        assert confirmed[0]["presence"] == "outside"
    finally:
        connection.close()
