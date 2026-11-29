"""Allowed and refused guest-stay status moves."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from app.residents.guests.decisions import (
    ALLOWED_GUEST_TRANSITIONS,
    TransitionRefused,
    move_guest_stays,
)

BLOCK_B = "d032aad6-a203-5ea0-ba9a-3a9257edbfc8"
HOST_ID = "b22de000-0000-4000-8000-000000000002"
WARDEN_ID = "e55fa000-0000-4000-8000-000000000005"
GATE_ID = "a11ce000-0000-4000-8000-000000000001"
ROOM_ID = "d4400000-0000-4000-8000-000000000004"
STAY_ID = "aa220000-0000-4000-8000-0000000000a1"
CREATED = "2026-09-30T00:00:00Z"
NOW = "2026-09-30T13:00:00Z"
ARRIVED = "2026-09-30T10:00:00Z"
STATUSES = ("pending", "approved", "rejected", "cancelled", "departed")
ALLOWED = sorted(ALLOWED_GUEST_TRANSITIONS)
FORBIDDEN = [
    (source, target)
    for source in STATUSES
    for target in STATUSES
    if (source, target) not in ALLOWED_GUEST_TRANSITIONS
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
          (?, 'warden', 'warden.sara', 'Sara Malik', '$argon2id$test', 'active', ?, ?),
          (?, 'gate', 'gate.fatima', 'Fatima Khan', '$argon2id$test', 'active', ?, ?)
        """,
        (
            HOST_ID,
            CREATED,
            CREATED,
            WARDEN_ID,
            CREATED,
            CREATED,
            GATE_ID,
            CREATED,
            CREATED,
        ),
    )
    connection.execute(
        "INSERT INTO staff (user_id, job_title) VALUES (?, 'Warden'), (?, 'Gatekeeper')",
        (WARDEN_ID, GATE_ID),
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
        (HOST_ID, ROOM_ID, CREATED, CREATED),
    )
    connection.commit()
    return connection


def _insert(connection: sqlite3.Connection, status: str, *, arrived: bool) -> None:
    decided = status in {"approved", "rejected"} or (status == "departed" and not arrived)
    paid = arrived or status == "departed"
    arrived_at = ARRIVED if arrived or status == "departed" else None
    arrived_by = GATE_ID if arrived_at else None
    departed_at = NOW if status == "departed" else None
    departed_by = GATE_ID if departed_at else None
    connection.execute(
        """
        INSERT INTO guest_stays (
          id, host_resident_id, guest_name, relation, guest_start_date, guest_end_date, reason,
          status, payment_status, payment_marked_by, payment_marked_at,
          decided_by, decided_at, decision_note,
          arrived_at, arrived_recorded_by, departed_at, departed_recorded_by,
          created_at, updated_at
        ) VALUES (
          ?, ?, 'Amina Yusuf', 'Cousin', '2026-09-29', '2026-10-01', 'Family visit.',
          ?, ?, ?, ?,
          ?, ?, NULL,
          ?, ?, ?, ?,
          ?, ?
        )
        """,
        (
            STAY_ID,
            HOST_ID,
            status,
            "paid" if paid else "unpaid",
            WARDEN_ID if paid else None,
            CREATED if paid else None,
            WARDEN_ID if decided or status == "departed" else None,
            CREATED if decided or status == "departed" else None,
            arrived_at,
            arrived_by,
            departed_at,
            departed_by,
            CREATED,
            CREATED,
        ),
    )


def _status(connection: sqlite3.Connection) -> str:
    row = connection.execute(
        "SELECT status, updated_at FROM guest_stays WHERE id = ?",
        (STAY_ID,),
    ).fetchone()
    return f"{row['status']}|{row['updated_at']}"


def _fields(target: str) -> dict[str, object]:
    if target in {"approved", "rejected"}:
        return {"decided_by": WARDEN_ID, "decided_at": NOW, "decision_note": None}
    if target == "cancelled":
        return {"decided_by": None, "decided_at": None, "decision_note": None}
    if target == "departed":
        return {"departed_at": NOW, "departed_recorded_by": GATE_ID}
    return {}


@pytest.mark.parametrize(("source", "target"), ALLOWED)
def test_allowed_guest_transition(database_path: Path, source: str, target: str) -> None:
    connection = _open(database_path)
    try:
        _insert(
            connection,
            source,
            arrived=target == "departed",
        )
        connection.commit()
        moved = move_guest_stays(
            connection,
            guest_stay_id=STAY_ID,
            from_statuses=(source,),
            to_status=target,
            updated_at=NOW,
            fields=_fields(target),
        )
        assert [row["status"] for row in moved] == [target]
        assert _status(connection).startswith(f"{target}|")
    finally:
        connection.close()


@pytest.mark.parametrize(("source", "target"), FORBIDDEN)
def test_forbidden_guest_transition(database_path: Path, source: str, target: str) -> None:
    connection = _open(database_path)
    try:
        _insert(connection, source, arrived=source == "departed")
        connection.commit()
        before = _status(connection)
        with pytest.raises(TransitionRefused):
            move_guest_stays(
                connection,
                guest_stay_id=STAY_ID,
                from_statuses=(source,),
                to_status=target,
                updated_at=NOW,
                fields=_fields(target),
            )
        assert _status(connection) == before
    finally:
        connection.close()
