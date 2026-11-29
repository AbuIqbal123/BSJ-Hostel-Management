"""Allowed and refused outing status moves."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from app.residents.outings.transitions import (
    ALLOWED_OUTING_TRANSITIONS,
    TransitionRefused,
    move_outings,
)

BLOCK_B = "d032aad6-a203-5ea0-ba9a-3a9257edbfc8"
RESIDENT_ID = "b22de000-0000-4000-8000-000000000002"
GATE_ID = "a11ce000-0000-4000-8000-000000000001"
ROOM_ID = "d4400000-0000-4000-8000-000000000004"
OUTING_ID = "e7700000-0000-4000-8000-000000000011"
CREATED = "2026-09-30T00:00:00Z"
EXPECTED = "2026-09-30T12:30:00Z"
GRACE = "2026-09-30T13:00:00Z"
EXITED = "2026-09-30T11:00:00Z"
RETURNED = "2026-09-30T12:00:00Z"
NOW = "2026-09-30T13:00:00Z"
HALL_DATE = "2026-09-30"
STATUSES = ("planned", "outside", "returned", "cancelled")
ALLOWED = sorted(ALLOWED_OUTING_TRANSITIONS)
FORBIDDEN = [
    (source, target)
    for source in STATUSES
    for target in STATUSES
    if (source, target) not in ALLOWED_OUTING_TRANSITIONS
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
          (?, 'gate', 'gate.fatima', 'Fatima Khan', '$argon2id$test', 'active', ?, ?)
        """,
        (RESIDENT_ID, CREATED, CREATED, GATE_ID, CREATED, CREATED),
    )
    connection.execute(
        "INSERT INTO staff (user_id, job_title) VALUES (?, 'Gatekeeper')",
        (GATE_ID,),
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


def _insert(connection: sqlite3.Connection, status: str) -> None:
    exited = EXITED if status in {"outside", "returned"} else None
    exit_by = GATE_ID if exited else None
    returned = RETURNED if status == "returned" else None
    return_by = GATE_ID if returned else None
    cancelled = NOW if status == "cancelled" else None
    connection.execute(
        """
        INSERT INTO outings (
          id, resident_id, permission_id, type, status, destination_id, place,
          expected_return_at, grace_ends_at, exited_at, exit_recorded_by,
          returned_at, return_recorded_by, created_at, updated_at, cancelled_at, hall_date
        ) VALUES (
          ?, ?, NULL, 'ordinary', ?, NULL, 'Library',
          ?, ?, ?, ?,
          ?, ?, ?, ?, ?, ?
        )
        """,
        (
            OUTING_ID,
            RESIDENT_ID,
            status,
            EXPECTED,
            GRACE,
            exited,
            exit_by,
            returned,
            return_by,
            CREATED,
            CREATED,
            cancelled,
            HALL_DATE,
        ),
    )


def _status(connection: sqlite3.Connection) -> str:
    row = connection.execute(
        "SELECT status, updated_at FROM outings WHERE id = ?",
        (OUTING_ID,),
    ).fetchone()
    return f"{row['status']}|{row['updated_at']}"


def _fields(target: str) -> dict[str, object]:
    if target == "outside":
        return {"exited_at": EXITED, "exit_recorded_by": GATE_ID}
    if target == "returned":
        return {"returned_at": RETURNED, "return_recorded_by": GATE_ID}
    if target == "cancelled":
        return {"cancelled_at": NOW}
    return {}


@pytest.mark.parametrize(("source", "target"), ALLOWED)
def test_allowed_outing_transition(database_path: Path, source: str, target: str) -> None:
    connection = _open(database_path)
    try:
        _insert(connection, source)
        connection.commit()
        moved = move_outings(
            connection,
            from_statuses=(source,),
            to_status=target,
            updated_at=NOW,
            outing_id=OUTING_ID,
            fields=_fields(target),
        )
        assert [row["status"] for row in moved] == [target]
        assert _status(connection).startswith(f"{target}|")
    finally:
        connection.close()


@pytest.mark.parametrize(("source", "target"), FORBIDDEN)
def test_forbidden_outing_transition(database_path: Path, source: str, target: str) -> None:
    connection = _open(database_path)
    try:
        _insert(connection, source)
        connection.commit()
        before = _status(connection)
        with pytest.raises(TransitionRefused):
            move_outings(
                connection,
                from_statuses=(source,),
                to_status=target,
                updated_at=NOW,
                outing_id=OUTING_ID,
                fields=_fields(target),
            )
        assert _status(connection) == before
    finally:
        connection.close()
