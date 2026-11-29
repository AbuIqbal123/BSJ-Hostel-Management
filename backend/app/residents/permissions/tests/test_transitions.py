"""Allowed and refused permission status moves."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from app.residents.permissions.records import expire_passed_permissions
from app.residents.permissions.transitions import (
    ALLOWED_PERMISSION_TRANSITIONS,
    TransitionRefused,
    move_permissions,
)

BLOCK_B = "d032aad6-a203-5ea0-ba9a-3a9257edbfc8"
RESIDENT_ID = "b22de000-0000-4000-8000-000000000002"
WARDEN_ID = "e55fa000-0000-4000-8000-000000000005"
ROOM_ID = "d4400000-0000-4000-8000-000000000004"
PERMISSION_ID = "f8800000-0000-4000-8000-000000000041"
CREATED = "2026-09-30T00:00:00Z"
DEPARTURE = "2026-09-30T10:00:00Z"
RETURN_AT = "2026-09-30T12:00:00Z"
NOW = "2026-09-30T13:00:00Z"
STATUSES = (
    "pending",
    "approved",
    "rejected",
    "cancelled",
    "in_use",
    "completed",
    "expired",
)
ALLOWED = sorted(ALLOWED_PERMISSION_TRANSITIONS)
FORBIDDEN = [
    (source, target)
    for source in STATUSES
    for target in STATUSES
    if (source, target) not in ALLOWED_PERMISSION_TRANSITIONS
]


def _open(path: Path) -> sqlite3.Connection:
    from app.shared.migrate import migrate

    migrate()
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys=ON;")
    connection.execute(
        """
        INSERT INTO rooms (id, block_id, number, label, bed_count, is_active)
        VALUES (?, ?, '204', 'B-204', 2, 1)
        """,
        (ROOM_ID, BLOCK_B),
    )
    connection.execute(
        """
        INSERT INTO users (
          id, role, username, full_name, password_hash, status, created_at, updated_at
        ) VALUES
          (?, 'resident', '24-GLLB-118', 'Aisha Khan', '$argon2id$test', 'active', ?, ?),
          (?, 'warden', 'warden.sara', 'Sara Malik', '$argon2id$test', 'active', ?, ?)
        """,
        (RESIDENT_ID, CREATED, CREATED, WARDEN_ID, CREATED, CREATED),
    )
    connection.execute(
        "INSERT INTO staff (user_id, job_title) VALUES (?, 'Warden')",
        (WARDEN_ID,),
    )
    connection.execute(
        """
        INSERT INTO residents (
          user_id, enrolment_number, course, room_id, guardian_name, guardian_phone,
          qr_token, presence, created_at, updated_at
        ) VALUES (
          ?, '24-GLLB-118', 'B.A.', ?, 'Rashid Khan', '+919876543210',
          'bsj:v1:test-resident-hall-pass', 'inside', ?, ?
        )
        """,
        (RESIDENT_ID, ROOM_ID, CREATED, CREATED),
    )
    connection.commit()
    return connection


def _insert(connection: sqlite3.Connection, status: str, permission_id: str = PERMISSION_ID) -> None:
    decided = status in {"approved", "rejected", "in_use", "completed", "expired"}
    connection.execute(
        """
        INSERT INTO permissions (
          id, resident_id, type, status, short_place, destination_detail, address, reason,
          departure_at, expected_return_at, decided_by, decided_at, decision_note,
          created_at, updated_at
        ) VALUES (
          ?, ?, 'late_night', ?, 'Library', NULL, NULL, 'Seminar.',
          ?, ?, ?, ?, NULL, ?, ?
        )
        """,
        (
            permission_id,
            RESIDENT_ID,
            status,
            DEPARTURE,
            RETURN_AT,
            WARDEN_ID if decided else None,
            NOW if decided else None,
            CREATED,
            CREATED,
        ),
    )


def _status(connection: sqlite3.Connection) -> tuple:
    row = connection.execute(
        "SELECT status, decided_by, updated_at FROM permissions WHERE id = ?",
        (PERMISSION_ID,),
    ).fetchone()
    return (row["status"], row["decided_by"], row["updated_at"])


def _fields(target: str) -> dict[str, object]:
    if target in {"approved", "rejected"}:
        return {"decided_by": WARDEN_ID, "decided_at": NOW, "decision_note": None}
    return {}


@pytest.mark.parametrize(("source", "target"), ALLOWED)
def test_allowed_permission_transition(
    database_path: Path, source: str, target: str
) -> None:
    connection = _open(database_path)
    try:
        _insert(connection, source)
        connection.commit()
        moved = move_permissions(
            connection,
            from_statuses=(source,),
            to_status=target,
            updated_at=NOW,
            permission_id=PERMISSION_ID,
            fields=_fields(target),
        )
        assert [row["status"] for row in moved] == [target]
        assert _status(connection)[0] == target
    finally:
        connection.close()


@pytest.mark.parametrize(("source", "target"), FORBIDDEN)
def test_forbidden_permission_transition(
    database_path: Path, source: str, target: str
) -> None:
    connection = _open(database_path)
    try:
        _insert(connection, source)
        connection.commit()
        before = _status(connection)
        with pytest.raises(TransitionRefused):
            move_permissions(
                connection,
                from_statuses=(source,),
                to_status=target,
                updated_at=NOW,
                permission_id=PERMISSION_ID,
                fields=_fields(target),
            )
        assert _status(connection) == before
    finally:
        connection.close()


def test_pending_permission_expires_when_departure_has_passed(database_path: Path) -> None:
    connection = _open(database_path)
    try:
        _insert(connection, "pending", PERMISSION_ID)
        later = "f8800000-0000-4000-8000-000000000042"
        connection.execute(
            """
            INSERT INTO permissions (
              id, resident_id, type, status, short_place, reason,
              departure_at, expected_return_at, created_at, updated_at
            ) VALUES (
              ?, ?, 'late_night', 'pending', 'Home', 'Visit.',
              '2026-09-30T14:00:00Z', '2026-09-30T18:00:00Z', ?, ?
            )
            """,
            (later, RESIDENT_ID, CREATED, CREATED),
        )
        approved = "f8800000-0000-4000-8000-000000000043"
        connection.execute(
            """
            INSERT INTO permissions (
              id, resident_id, type, status, short_place, reason,
              departure_at, expected_return_at, decided_by, decided_at,
              created_at, updated_at
            ) VALUES (
              ?, ?, 'late_night', 'approved', 'Market', 'Errand.',
              '2026-09-30T08:00:00Z', '2026-09-30T18:00:00Z', ?, ?, ?, ?
            )
            """,
            (approved, RESIDENT_ID, WARDEN_ID, CREATED, CREATED, CREATED),
        )
        connection.commit()
        assert expire_passed_permissions(connection, NOW, resident_id=RESIDENT_ID) == 1
        stored = {
            row["id"]: (row["status"], row["decided_by"])
            for row in connection.execute(
                "SELECT id, status, decided_by FROM permissions"
            )
        }
        assert stored[PERMISSION_ID] == ("expired", None)
        assert stored[later][0] == "pending"
        assert stored[approved][0] == "approved"
    finally:
        connection.close()
