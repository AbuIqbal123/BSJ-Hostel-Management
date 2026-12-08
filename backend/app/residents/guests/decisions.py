"""Roommate resolution and compare-and-set guest-stay writes.

Approve and reject already lived here. Cancel, arrival, departure, and
offboard cancel use the same allowed-transitions table.
"""

from __future__ import annotations

import sqlite3
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

from app.shared.db import INTEGRITY_ERRORS
from app.shared.status_moves import TransitionRefused as TransitionRefused
from app.shared.status_moves import move_status

StayStatus = Literal["pending", "approved", "rejected"]

ALLOWED_GUEST_TRANSITIONS: frozenset[tuple[str, str]] = frozenset(
    {
        ("pending", "approved"),
        ("pending", "rejected"),
        ("pending", "cancelled"),
        ("pending", "departed"),
        ("approved", "cancelled"),
        ("approved", "departed"),
    }
)

_GUEST_FIELDS = frozenset(
    {
        "decided_by",
        "decided_at",
        "decision_note",
        "arrived_at",
        "arrived_recorded_by",
        "departed_at",
        "departed_recorded_by",
    }
)
_GUEST_RETURNING = "id, guest_name, status"


class DuplicateDecisionError(Exception):
    """This person already recorded this role on this stay.

    Routes map this to 409. The first row is left as it is.
    """


class GuestStayNotFoundError(Exception):
    """No guest stay has this id."""


class StayNotPendingError(Exception):
    """Only a pending guest stay can take a decision."""


@dataclass(frozen=True)
class RecordedDecision:
    role: str
    actor_user_id: str
    actor_name: str
    decision: str
    decided_at: str
    note: str | None


@dataclass(frozen=True)
class DecisionSummary:
    decisions: tuple[RecordedDecision, ...]
    roommate_approval_required: bool
    waiting_on_roommate: bool
    waiting_on_provost: bool


def awaiting_roommate_sql() -> str:
    """Pending stays this resident still has to decide as a current roommate.

    Bind her user id twice: once for the room, then for the missing decision.
    """
    return """
    guest_stays.status = 'pending'
    AND EXISTS (
      SELECT 1
      FROM residents AS host_resident
      JOIN residents AS roommate
        ON roommate.room_id = host_resident.room_id
       AND roommate.user_id <> host_resident.user_id
      JOIN users AS roommate_user ON roommate_user.id = roommate.user_id
      WHERE host_resident.user_id = guest_stays.host_resident_id
        AND roommate.user_id = ?
        AND roommate_user.status = 'active'
    )
    AND NOT EXISTS (
      SELECT 1
      FROM guest_stay_decisions
      WHERE guest_stay_id = guest_stays.id
        AND actor_user_id = ?
        AND role = 'roommate'
    )
    AND guest_stays.guest_identity_uploaded_at IS NOT NULL
    """


def decision_summary(
    connection: sqlite3.Connection,
    *,
    guest_stay_id: str,
    host_resident_id: str,
    status: str,
) -> DecisionSummary:
    """Who has decided, and who must still say yes, from current roommates."""
    rows = connection.execute(
        """
        SELECT
          guest_stay_decisions.role,
          guest_stay_decisions.actor_user_id,
          users.full_name AS actor_name,
          guest_stay_decisions.decision,
          guest_stay_decisions.decided_at,
          guest_stay_decisions.note
        FROM guest_stay_decisions
        JOIN users ON users.id = guest_stay_decisions.actor_user_id
        WHERE guest_stay_decisions.guest_stay_id = ?
        ORDER BY guest_stay_decisions.decided_at,
                 guest_stay_decisions.role,
                 guest_stay_decisions.actor_user_id
        """,
        (guest_stay_id,),
    ).fetchall()
    decisions = tuple(
        RecordedDecision(
            role=row["role"],
            actor_user_id=row["actor_user_id"],
            actor_name=row["actor_name"],
            decision=row["decision"],
            decided_at=row["decided_at"],
            note=row["note"],
        )
        for row in rows
    )
    required_roommates = active_roommate_user_ids(connection, host_resident_id)
    pending = status == "pending"
    approved_roommates = {
        item.actor_user_id
        for item in decisions
        if item.role == "roommate" and item.decision == "approved"
    }
    has_provost_approval = any(
        item.role == "provost" and item.decision == "approved" for item in decisions
    )
    return DecisionSummary(
        decisions=decisions,
        roommate_approval_required=bool(required_roommates),
        waiting_on_roommate=pending and not (set(required_roommates) <= approved_roommates),
        waiting_on_provost=pending and not has_provost_approval,
    )


def active_roommate_user_ids(
    connection: sqlite3.Connection, host_resident_id: str
) -> list[str]:
    rows = connection.execute(
        """
        SELECT roommates.user_id
        FROM residents AS host
        JOIN residents AS roommates
          ON roommates.room_id = host.room_id
         AND roommates.user_id <> host.user_id
        JOIN users ON users.id = roommates.user_id
        WHERE host.user_id = ?
          AND users.status = 'active'
        ORDER BY roommates.user_id
        """,
        (host_resident_id,),
    ).fetchall()
    return [row[0] for row in rows]


def apply_decision(
    connection: sqlite3.Connection,
    *,
    guest_stay_id: str,
    actor_user_id: str,
    role: str,
    decision: str,
    note: str | None,
    now_text: str,
    host_resident_id: str | None = None,
    stay_status: str | None = None,
) -> StayStatus:
    """Append one decision and move the stay when the required yeses or a no are in."""
    if host_resident_id is None or stay_status is None:
        stay = connection.execute(
            """
            SELECT host_resident_id, status
            FROM guest_stays
            WHERE id = ?
            """,
            (guest_stay_id,),
        ).fetchone()
        if stay is None:
            raise GuestStayNotFoundError("That guest stay was not found.")
        host_resident_id, status = stay[0], stay[1]
    else:
        status = stay_status
    if status != "pending":
        raise StayNotPendingError("Only a pending guest stay can be decided.")
    stored_note = _clean_note(note)
    try:
        inserted = connection.execute(
            """
            INSERT INTO guest_stay_decisions (
              id, guest_stay_id, actor_user_id, role, decision, note, decided_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT (guest_stay_id, actor_user_id, role) DO NOTHING
            RETURNING id
            """,
            (
                str(uuid.uuid4()),
                guest_stay_id,
                actor_user_id,
                role,
                decision,
                stored_note,
                now_text,
            ),
        ).fetchone()
    except INTEGRITY_ERRORS as exc:
        if _already_decided(connection, guest_stay_id, actor_user_id, role):
            raise DuplicateDecisionError(
                "This person already recorded a decision for this stay in this role."
            ) from exc
        raise
    if inserted is None:
        raise DuplicateDecisionError(
            "This person already recorded a decision for this stay in this role."
        )
    if decision == "rejected":
        _reject(connection, guest_stay_id, role, actor_user_id, stored_note, now_text)
        return "rejected"
    state_rows = connection.execute(
        """
        SELECT 'provost' AS kind, actor_user_id AS id, note, decided_at
        FROM guest_stay_decisions
        WHERE guest_stay_id = ? AND role = 'provost' AND decision = 'approved'
        UNION ALL
        SELECT 'roommate_approved', actor_user_id, NULL, NULL
        FROM guest_stay_decisions
        WHERE guest_stay_id = ? AND role = 'roommate' AND decision = 'approved'
        UNION ALL
        SELECT 'roommate_required', roommates.user_id, NULL, NULL
        FROM residents AS host
        JOIN residents AS roommates
          ON roommates.room_id = host.room_id AND roommates.user_id <> host.user_id
        JOIN users ON users.id = roommates.user_id
        WHERE host.user_id = ? AND users.status = 'active'
        """,
        (guest_stay_id, guest_stay_id, host_resident_id),
    ).fetchall()
    provost_rows = [r for r in state_rows if r[0] == "provost"]
    if provost_rows:
        provost = min(provost_rows, key=lambda r: (r[3] or "", r[1]))
        required = {r[1] for r in state_rows if r[0] == "roommate_required"}
        approved = {r[1] for r in state_rows if r[0] == "roommate_approved"}
        if required <= approved:
            _mark_approved(connection, guest_stay_id, provost[1], provost[2], now_text)
            return "approved"
    return "pending"


def _clean_note(note: str | None) -> str | None:
    if note is None:
        return None
    stripped = note.strip()
    if stripped == "":
        return None
    return stripped


def _already_decided(
    connection: sqlite3.Connection,
    guest_stay_id: str,
    actor_user_id: str,
    role: str,
) -> bool:
    row = connection.execute(
        """
        SELECT 1
        FROM guest_stay_decisions
        WHERE guest_stay_id = ? AND actor_user_id = ? AND role = ?
        """,
        (guest_stay_id, actor_user_id, role),
    ).fetchone()
    return row is not None


def _reject(
    connection: sqlite3.Connection,
    guest_stay_id: str,
    role: str,
    actor_user_id: str,
    note: str | None,
    now_text: str,
) -> None:
    if role == "provost":
        fields: dict[str, object] = {
            "decided_by": actor_user_id,
            "decided_at": now_text,
            "decision_note": note,
        }
    else:
        fields = {"decided_by": None, "decided_at": None}
    move_guest_stays(
        connection,
        guest_stay_id=guest_stay_id,
        from_statuses=("pending",),
        to_status="rejected",
        updated_at=now_text,
        fields=fields,
    )


def _approving_provost(
    connection: sqlite3.Connection, guest_stay_id: str
) -> tuple | None:
    return connection.execute(
        """
        SELECT actor_user_id, note
        FROM guest_stay_decisions
        WHERE guest_stay_id = ?
          AND role = 'provost'
          AND decision = 'approved'
        ORDER BY decided_at
        LIMIT 1
        """,
        (guest_stay_id,),
    ).fetchone()


def _mark_approved(
    connection: sqlite3.Connection,
    guest_stay_id: str,
    provost_user_id: str,
    note: str | None,
    now_text: str,
) -> bool:
    moved = move_guest_stays(
        connection,
        guest_stay_id=guest_stay_id,
        from_statuses=("pending",),
        to_status="approved",
        updated_at=now_text,
        fields={
            "decided_by": provost_user_id,
            "decided_at": now_text,
            "decision_note": note,
        },
    )
    return bool(moved)


def _roommates_have_approved(
    connection: sqlite3.Connection,
    guest_stay_id: str,
    host_resident_id: str,
) -> bool:
    required = active_roommate_user_ids(connection, host_resident_id)
    if not required:
        return True
    rows = connection.execute(
        """
        SELECT actor_user_id
        FROM guest_stay_decisions
        WHERE guest_stay_id = ?
          AND role = 'roommate'
          AND decision = 'approved'
        """,
        (guest_stay_id,),
    ).fetchall()
    approved = {row[0] for row in rows}
    return set(required) <= approved


def move_guest_stays(
    connection: sqlite3.Connection,
    *,
    from_statuses: Sequence[str],
    to_status: str,
    updated_at: str,
    guest_stay_id: str | None = None,
    host_resident_id: str | None = None,
    host_resident_ids: Sequence[str] | None = None,
    require_arrived: bool = False,
    require_not_arrived: bool = False,
    require_not_departed: bool = False,
    require_paid: bool = False,
    fields: Mapping[str, object] | None = None,
) -> list[sqlite3.Row]:
    """Set status where the stay is still one of from_statuses."""
    if guest_stay_id is None and host_resident_id is None and host_resident_ids is None:
        raise ValueError("guest_stay_id, host_resident_id, or host_resident_ids")
    match: list[tuple[str, object]] = []
    if guest_stay_id is not None:
        match.append(("id = ?", guest_stay_id))
    if host_resident_id is not None:
        match.append(("host_resident_id = ?", host_resident_id))
    conditions: list[str] = []
    if require_arrived:
        conditions.append("arrived_at IS NOT NULL")
    if require_not_arrived:
        conditions.append("arrived_at IS NULL")
    if require_not_departed:
        conditions.append("departed_at IS NULL")
    if require_paid:
        conditions.append("payment_status = 'paid'")
    return move_status(
        connection,
        table="guest_stays",
        allowed=ALLOWED_GUEST_TRANSITIONS,
        settable=_GUEST_FIELDS,
        returning=_GUEST_RETURNING,
        from_statuses=from_statuses,
        to_status=to_status,
        updated_at=updated_at,
        match=match,
        match_in=(
            ("host_resident_id", host_resident_ids)
            if host_resident_ids is not None
            else None
        ),
        conditions=conditions,
        fields=fields,
    )


def stamp_guest_arrival(
    connection: sqlite3.Connection,
    *,
    guest_stay_id: str,
    arrived_at: str,
    arrived_recorded_by: str,
    updated_at: str,
) -> sqlite3.Row | None:
    """Record arrival on an approved stay. Status stays approved."""
    return connection.execute(
        """
        UPDATE guest_stays
        SET
          arrived_at = ?,
          arrived_recorded_by = ?,
          updated_at = ?
        WHERE id = ?
          AND status = 'approved'
          AND payment_status = 'paid'
          AND arrived_at IS NULL
          AND departed_at IS NULL
        RETURNING id, guest_name, status
        """,
        (arrived_at, arrived_recorded_by, updated_at, guest_stay_id),
    ).fetchone()


def cancel_host_guest_stay(
    connection: sqlite3.Connection,
    *,
    guest_stay_id: str,
    host_resident_id: str,
    updated_at: str,
) -> sqlite3.Row | None:
    rows = move_guest_stays(
        connection,
        guest_stay_id=guest_stay_id,
        host_resident_id=host_resident_id,
        from_statuses=("pending", "approved"),
        to_status="cancelled",
        updated_at=updated_at,
        require_not_arrived=True,
        fields={"decided_by": None, "decided_at": None, "decision_note": None},
    )
    return rows[0] if rows else None


def cancel_unarrived_guest_stays(
    connection: sqlite3.Connection,
    *,
    host_resident_id: str | None = None,
    host_resident_ids: Sequence[str] | None = None,
    updated_at: str,
) -> None:
    move_guest_stays(
        connection,
        host_resident_id=host_resident_id,
        host_resident_ids=host_resident_ids,
        from_statuses=("pending", "approved"),
        to_status="cancelled",
        updated_at=updated_at,
        require_not_arrived=True,
        require_not_departed=True,
        fields={"decided_by": None, "decided_at": None, "decision_note": None},
    )


def depart_guest_stay(
    connection: sqlite3.Connection,
    *,
    guest_stay_id: str,
    departed_at: str,
    departed_recorded_by: str,
    updated_at: str,
) -> sqlite3.Row | None:
    """Record departure for an arrived guest. Approved or still-pending stays."""
    rows = move_guest_stays(
        connection,
        guest_stay_id=guest_stay_id,
        from_statuses=("approved", "pending"),
        to_status="departed",
        updated_at=updated_at,
        require_arrived=True,
        require_not_departed=True,
        fields={
            "departed_at": departed_at,
            "departed_recorded_by": departed_recorded_by,
        },
    )
    return rows[0] if rows else None


def refresh_pending_guest_approvals_for_room(
    connection: sqlite3.Connection,
    *,
    room_id: str,
    now_text: str,
    trigger_actor_user_id: str | None = None,
    trigger_reason: str | None = None,
) -> list:
    """Approve pending stays hosted from this room when the hall yes is in and no roommate remains.

    Writes the same audit and host inbox row as a staff approve. Returns push jobs
    for the caller to dispatch after commit.
    """
    from app.residents.guests.records import record_guest_stay
    from app.residents.notifications.records import _guest_quieter, record_decision
    from app.shared.push import PushJob

    stays = connection.execute(
        """
        SELECT
          guest_stays.id AS id,
          guest_stays.host_resident_id AS host_resident_id,
          guest_stays.guest_name AS guest_name,
          guest_stays.guest_start_date AS guest_start_date,
          guest_stays.guest_end_date AS guest_end_date
        FROM guest_stays
        JOIN residents ON residents.user_id = guest_stays.host_resident_id
        WHERE guest_stays.status = 'pending'
          AND residents.room_id = ?
          AND guest_stays.arrived_at IS NULL
        """,
        (room_id,),
    ).fetchall()
    if not stays:
        return []
    room_resident_ids = {
        row[0]
        for row in connection.execute(
            """
            SELECT residents.user_id
            FROM residents
            JOIN users ON users.id = residents.user_id
            WHERE residents.room_id = ? AND users.status = 'active'
            """,
            (room_id,),
        ).fetchall()
    }
    stay_ids = [stay[0] for stay in stays]
    provost_by_stay: dict[str, tuple[str, str, str | None, str]] = {}
    roommate_decisions_by_stay: dict[str, set[str]] = {}
    for start in range(0, len(stay_ids), 100):
        chunk = stay_ids[start : start + 100]
        placeholders = ", ".join("?" for _ in chunk)
        decision_rows = connection.execute(
            f"""
            SELECT d.guest_stay_id, d.role, d.actor_user_id, d.decision, d.note, d.decided_at,
                   u.full_name AS actor_name
            FROM guest_stay_decisions AS d
            LEFT JOIN users AS u ON u.id = d.actor_user_id
            WHERE d.guest_stay_id IN ({placeholders})
            """,
            chunk,
        ).fetchall()
        for row in decision_rows:
            sid, row_role, actor_id, row_decision, row_note, row_decided_at, actor_name = (
                row[0],
                row[1],
                row[2],
                row[3],
                row[4],
                row[5],
                row[6],
            )
            if row_role == "provost" and row_decision == "approved":
                cand = (
                    row_decided_at or "",
                    actor_id,
                    row_note,
                    actor_name or "the Hall Office",
                )
                prev = provost_by_stay.get(sid)
                if prev is None or (cand[0], cand[1]) < (prev[0], prev[1]):
                    provost_by_stay[sid] = cand
            elif row_role == "roommate":
                roommate_decisions_by_stay.setdefault(sid, set()).add(actor_id)

    jobs: list[PushJob] = []
    pending_roommate_notices: list[tuple[tuple, str]] = []
    stay_by_id = {stay[0]: stay for stay in stays}

    for stay in stays:
        stay_id, host_id, guest_name = stay[0], stay[1], stay[2]
        provost = provost_by_stay.get(stay_id)
        if provost is None:
            continue
        required_roommates = room_resident_ids - {host_id}
        decided_roommates = roommate_decisions_by_stay.get(stay_id, set())
        missing_roommates = sorted(required_roommates - decided_roommates)
        if missing_roommates:
            for roommate_id in missing_roommates:
                pending_roommate_notices.append((stay, roommate_id))
            continue
        _decided_at, provost_id, provost_note, by_name = provost
        if not _mark_approved(connection, stay_id, provost_id, provost_note, now_text):
            continue
        audit_actor = trigger_actor_user_id or provost_id
        reason_tail = (
            f" after {trigger_reason}."
            if trigger_reason is not None and trigger_reason.strip()
            else "."
        )
        record_guest_stay(
            connection,
            now_text,
            audit_actor,
            "guest_stay.approved",
            stay_id,
            f"{by_name} approved a guest stay for {guest_name}{reason_tail}",
        )
        jobs.append(
            record_decision(
                connection,
                kind="guest_stay_decided",
                record_id=stay_id,
                resident_id=host_id,
                decision="approved",
                now_text=now_text,
                what=f"guest stay for {guest_name}",
                noun="guest stay",
                by_name=by_name,
            )
        )

    if pending_roommate_notices:
        sentence = "Your roommate has requested a guest stay"
        for start in range(0, len(pending_roommate_notices), 100):
            chunk = pending_roommate_notices[start : start + 100]
            placeholders = ", ".join(
                "(?, ?, 'guest_stay_roommate_requested', ?, '', NULL, ?)" for _ in chunk
            )
            params: list[object] = []
            for stay, roommate_id in chunk:
                params.extend((str(uuid.uuid4()), roommate_id, stay[0], now_text))
            inserted = connection.execute(
                f"""
                INSERT INTO resident_notifications (
                  id, resident_id, kind, record_id, actor_user_id, decision, created_at
                ) VALUES {placeholders}
                ON CONFLICT (kind, record_id, resident_id, actor_user_id) DO NOTHING
                RETURNING id, record_id, resident_id
                """,
                params,
            ).fetchall()
            for ret in inserted:
                notice_id, ret_stay_id, roommate_id = ret[0], ret[1], ret[2]
                stay = stay_by_id[ret_stay_id]
                jobs.append(
                    PushJob(
                        title=sentence,
                        body=sentence,
                        subtitle=_guest_quieter(stay[2], stay[3], stay[4]),
                        kind="guest_stay_roommate_requested",
                        record_id=stay[0],
                        resident_id=roommate_id,
                        notification_id=notice_id,
                        user_ids=(roommate_id,),
                    )
                )
    return jobs
