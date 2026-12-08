"""End a residency the way self-delete already does.

The provost and the resident share this. The caller decides who is acting
and how a refusal is told. A resident already on the utility room is left
as she is.
"""

from __future__ import annotations

import secrets
import sqlite3
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

from app.residents.guests.decisions import (
    cancel_unarrived_guest_stays,
    refresh_pending_guest_approvals_for_room,
)
from app.residents.outings.transitions import move_outings
from app.residents.permissions.transitions import move_permissions
from app.shared import clock
from app.shared.audit import record_audit, record_audits
from app.shared.auth.accounts import revoke_live_sessions
from app.shared.auth.security import hash_password
from app.shared.late_notices import purge_guest_evidence_blobs
from app.shared.presence import move_presence, move_presence_many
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
    actor_name: str | None = None,
    push_jobs: list | None = None,
) -> LeaveRefusal | None:
    row = connection.execute(
        """
        SELECT
          users.full_name AS full_name,
          residents.room_id AS room_id,
          residents.presence AS presence,
          EXISTS (
            SELECT 1 FROM outings
            WHERE outings.resident_id = residents.user_id AND outings.status = 'outside'
          ) AS has_outside_outing,
          EXISTS (
            SELECT 1 FROM guest_stays
            WHERE guest_stays.host_resident_id = residents.user_id
              AND guest_stays.arrived_at IS NOT NULL
              AND guest_stays.departed_at IS NULL
          ) AS has_guest_in_hall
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
    if row["presence"] == "outside" or row["has_outside_outing"]:
        return LeaveRefusal("account_in_use", "outside")
    if row["has_guest_in_hall"]:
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
    revoke_live_sessions(connection, resident_id, now_text)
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
          token_version = token_version + 1,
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
          identity_document_kind = NULL,
          identity_document_note = NULL,
          identity_document_original_name = NULL,
          identity_document_content_type = NULL,
          identity_document_uploaded_at = NULL,
          identity_document_uploaded_by = NULL,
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
    connection.execute(
        "DELETE FROM resident_identity_documents WHERE resident_user_id = ?",
        (resident_id,),
    )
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
        resolved_actor_name = actor_name
        if resolved_actor_name is None:
            actor = connection.execute(
                "SELECT full_name FROM users WHERE id = ?",
                (actor_user_id,),
            ).fetchone()
            resolved_actor_name = actor["full_name"]
        action = "resident.offboarded"
        summary = f"{resolved_actor_name} offboarded resident {row['full_name']}."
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


def end_residencies_batch(
    connection: sqlite3.Connection,
    resident_ids: Sequence[str],
    *,
    actor_user_id: str,
    actor_name: str,
    push_jobs: list | None = None,
) -> list[tuple[str, LeaveRefusal | None]]:
    """Batch-offboard multiple residents in O(1) SQL queries, preserving input order."""
    if not resident_ids:
        return []
    unique_ids = list(dict.fromkeys(resident_ids))
    by_id: dict[str, sqlite3.Row] = {}
    for start in range(0, len(unique_ids), 100):
        chunk = unique_ids[start : start + 100]
        marks = ", ".join("?" for _ in chunk)
        rows = connection.execute(
            f"""
            SELECT
              residents.user_id,
              users.full_name AS full_name,
              residents.room_id AS room_id,
              residents.presence AS presence,
              EXISTS (
                SELECT 1 FROM outings
                WHERE outings.resident_id = residents.user_id AND outings.status = 'outside'
              ) AS has_outside_outing,
              EXISTS (
                SELECT 1 FROM guest_stays
                WHERE guest_stays.host_resident_id = residents.user_id
                  AND guest_stays.arrived_at IS NOT NULL
                  AND guest_stays.departed_at IS NULL
              ) AS has_guest_in_hall
            FROM residents
            JOIN users ON users.id = residents.user_id
            WHERE residents.user_id IN ({marks})
            """,
            chunk,
        ).fetchall()
        for row in rows:
            by_id[row["user_id"]] = row

    outcomes: list[tuple[str, LeaveRefusal | None]] = []
    eligible: list[str] = []
    seen_eligible: set[str] = set()
    for resident_id in resident_ids:
        row = by_id.get(resident_id)
        if row is None:
            outcomes.append((resident_id, LeaveRefusal("not_found", "missing")))
            continue
        if row["room_id"] == FORMER_ROOM_ID:
            outcomes.append((resident_id, None))
            continue
        if row["presence"] == "outside" or row["has_outside_outing"]:
            outcomes.append((resident_id, LeaveRefusal("account_in_use", "outside")))
            continue
        if row["has_guest_in_hall"]:
            outcomes.append((resident_id, LeaveRefusal("account_in_use", "guest_in_hall")))
            continue
        outcomes.append((resident_id, None))
        if resident_id not in seen_eligible:
            seen_eligible.add(resident_id)
            eligible.append(resident_id)

    if not eligible:
        return outcomes

    now_text = clock.format_instant(clock.utc_now())
    move_outings(
        connection,
        from_statuses=("planned",),
        to_status="cancelled",
        updated_at=now_text,
        resident_ids=eligible,
        fields={"cancelled_at": now_text},
    )
    move_permissions(
        connection,
        from_statuses=("pending", "approved"),
        to_status="cancelled",
        updated_at=now_text,
        resident_ids=eligible,
    )
    cancel_unarrived_guest_stays(
        connection,
        host_resident_ids=eligible,
        updated_at=now_text,
    )
    _former_room(connection)
    retired_hash = hash_password(secrets.token_urlsafe(32))
    for start in range(0, len(eligible), 100):
        chunk = eligible[start : start + 100]
        marks = ", ".join("?" for _ in chunk)
        connection.execute(
            f"""
            UPDATE sessions
            SET revoked_at = ?
            WHERE user_id IN ({marks}) AND revoked_at IS NULL
            """,
            [now_text, *chunk],
        )
        connection.execute(
            f"""
            UPDATE users
            SET
              username = 'deleted-' || id,
              full_name = 'Deleted account',
              password_hash = ?,
              status = 'suspended',
              token_version = token_version + 1,
              updated_at = ?
            WHERE id IN ({marks})
            """,
            [retired_hash, now_text, *chunk],
        )
        connection.execute(
            f"""
            UPDATE residents
            SET
              enrolment_number = 'deleted-' || user_id,
              course = NULL,
              room_id = ?,
              guardian_name = 'Deleted',
              guardian_phone = '+910000000000',
              phone = NULL,
              qr_token = 'bsj:v1:' || lower(hex(randomblob(24))),
              identity_document_kind = NULL,
              identity_document_note = NULL,
              identity_document_original_name = NULL,
              identity_document_content_type = NULL,
              identity_document_uploaded_at = NULL,
              identity_document_uploaded_by = NULL,
              updated_at = ?
            WHERE user_id IN ({marks})
            """,
            [FORMER_ROOM_ID, now_text, *chunk],
        )
        connection.execute(
            f"DELETE FROM resident_identity_documents WHERE resident_user_id IN ({marks})",
            chunk,
        )
    move_presence_many(
        connection,
        from_presence="inside",
        to_presence="inside",
        updated_at=now_text,
        user_ids=eligible,
    )
    purge_guest_evidence_blobs(
        connection,
        now_text=now_text,
        host_resident_ids=eligible,
    )
    distinct_rooms = list(dict.fromkeys(by_id[rid]["room_id"] for rid in eligible))
    for room_id in distinct_rooms:
        jobs = refresh_pending_guest_approvals_for_room(
            connection,
            room_id=room_id,
            now_text=now_text,
            trigger_actor_user_id=actor_user_id,
            trigger_reason="a roommate was offboarded",
        )
        if push_jobs is not None:
            push_jobs.extend(jobs)
    record_audits(
        connection,
        [
            (
                now_text,
                actor_user_id,
                "resident.offboarded",
                "resident",
                rid,
                f"{actor_name} offboarded resident {by_id[rid]['full_name']}.",
            )
            for rid in eligible
        ],
    )
    return outcomes


def _former_room(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        INSERT OR IGNORE INTO rooms (id, block_id, number, label, bed_count, is_active)
        VALUES (?, ?, 'former', 'Utility-former', 100000, 0)
        """,
        (FORMER_ROOM_ID, _UTILITY_BLOCK_ID),
    )
