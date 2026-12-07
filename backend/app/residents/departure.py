"""End a residency the way self-delete already does.

The provost and the resident share this. The caller decides who is acting
and how a refusal is told. A resident already on the utility room is left
as she is.
"""

from __future__ import annotations

import secrets
import sqlite3
from dataclasses import dataclass
from typing import Literal

from app.residents.guests.decisions import (
    cancel_unarrived_guest_stays,
    refresh_pending_guest_approvals_for_room,
)
from app.residents.guests.evidence_retention import purge_guest_evidence_blobs
from app.residents.identity.documents import clear_identity_document
from app.residents.outings.transitions import move_outings
from app.residents.permissions.transitions import move_permissions
from app.shared import clock
from app.shared.audit import record_audit
from app.shared.auth.accounts import end_access
from app.shared.auth.security import hash_password
from app.shared.presence import move_presence
from app.staff.office.records import FORMER_ROOM_ID, new_hall_pass_token

LeaveKind = Literal["self", "provost"]
RefusalCode = Literal["account_in_use", "not_found"]
RefusalReason = Literal["outside", "guest_in_hall", "missing"]

_UTILITY_BLOCK_ID = "916c689d-598e-55b4-b3dc-fcf7120ca3b1"

_OUTSIDE = {
    "self": "Return to the hall before deleting your account.",
    "provost": "Return to the hall before this resident can leave.",
}
_GUEST = {
    "self": "A guest is still in the hall, so this account cannot be deleted yet.",
    "provost": "A guest is still in the hall, so this resident cannot leave yet.",
}
_MISSING = "That record was not found."


@dataclass(frozen=True)
class LeaveRefusal:
    code: RefusalCode
    reason: RefusalReason


def leave_message(kind: LeaveKind, refusal: LeaveRefusal) -> str:
    if refusal.reason == "outside":
        return _OUTSIDE[kind]
    if refusal.reason == "guest_in_hall":
        return _GUEST[kind]
    return _MISSING


def end_residency(
    connection: sqlite3.Connection,
    resident_id: str,
    *,
    actor_user_id: str,
    kind: LeaveKind,
    push_jobs: list | None = None,
) -> LeaveRefusal | None:
    row = connection.execute(
        """
        SELECT users.full_name AS full_name, residents.room_id AS room_id, residents.presence AS presence
        FROM residents
        JOIN users ON users.id = residents.user_id
        WHERE residents.user_id = ?
        """,
        (resident_id,),
    ).fetchone()
    if row is None:
        return LeaveRefusal("not_found", "missing")
    if row["room_id"] == FORMER_ROOM_ID:
        return None
    if row["presence"] == "outside":
        return LeaveRefusal("account_in_use", "outside")
    outside = connection.execute(
        """
        SELECT 1 FROM outings
        WHERE resident_id = ? AND status = 'outside'
        """,
        (resident_id,),
    ).fetchone()
    if outside is not None:
        return LeaveRefusal("account_in_use", "outside")
    guest = connection.execute(
        """
        SELECT 1 FROM guest_stays
        WHERE host_resident_id = ?
          AND arrived_at IS NOT NULL
          AND departed_at IS NULL
        """,
        (resident_id,),
    ).fetchone()
    if guest is not None:
        return LeaveRefusal("account_in_use", "guest_in_hall")

    now_text = clock.format_instant(clock.utc_now())
    left_room_id = row["room_id"]
    move_outings(
        connection,
        from_statuses=("planned",),
        to_status="cancelled",
        updated_at=now_text,
        resident_id=resident_id,
        fields={"cancelled_at": now_text},
    )
    move_permissions(
        connection,
        from_statuses=("pending", "approved"),
        to_status="cancelled",
        updated_at=now_text,
        resident_id=resident_id,
    )
    cancel_unarrived_guest_stays(
        connection,
        host_resident_id=resident_id,
        updated_at=now_text,
    )
    end_access(connection, resident_id, now_text)
    _former_room(connection)
    retired = f"deleted-{resident_id}"
    connection.execute(
        """
        UPDATE users
        SET
          username = ?,
          full_name = 'Deleted account',
          password_hash = ?,
          status = 'suspended',
          updated_at = ?
        WHERE id = ?
        """,
        (retired, hash_password(secrets.token_urlsafe(32)), now_text, resident_id),
    )
    connection.execute(
        """
        UPDATE residents
        SET
          enrolment_number = ?,
          course = NULL,
          room_id = ?,
          guardian_name = 'Deleted',
          guardian_phone = '+910000000000',
          phone = NULL,
          qr_token = ?,
          updated_at = ?
        WHERE user_id = ?
        """,
        (
            retired,
            FORMER_ROOM_ID,
            new_hall_pass_token(),
            now_text,
            resident_id,
        ),
    )
    move_presence(
        connection,
        user_id=resident_id,
        from_presence="inside",
        to_presence="inside",
        updated_at=now_text,
    )
    clear_identity_document(connection, resident_id)
    purge_guest_evidence_blobs(
        connection,
        now_text=now_text,
        host_resident_id=resident_id,
    )
    jobs = refresh_pending_guest_approvals_for_room(
        connection,
        room_id=left_room_id,
        now_text=now_text,
        trigger_actor_user_id=actor_user_id,
        trigger_reason="a roommate was offboarded",
    )
    if push_jobs is not None:
        push_jobs.extend(jobs)
    if kind == "self":
        action = "resident.deleted"
        summary = "The resident deleted her account."
        entity = "person"
    else:
        actor = connection.execute(
            "SELECT full_name FROM users WHERE id = ?",
            (actor_user_id,),
        ).fetchone()
        actor_name = actor["full_name"]
        action = "resident.offboarded"
        summary = f"{actor_name} offboarded resident {row['full_name']}."
        entity = "resident"
    record_audit(
        connection,
        now_text,
        actor_user_id,
        action,
        entity,
        resident_id,
        summary,
    )
    return None


def _former_room(connection: sqlite3.Connection) -> None:
    existing = connection.execute(
        "SELECT id FROM rooms WHERE id = ?",
        (FORMER_ROOM_ID,),
    ).fetchone()
    if existing is not None:
        return
    connection.execute(
        """
        INSERT INTO rooms (id, block_id, number, label, bed_count, is_active)
        VALUES (?, ?, 'former', 'Utility-former', 100000, 0)
        """,
        (FORMER_ROOM_ID, _UTILITY_BLOCK_ID),
    )
