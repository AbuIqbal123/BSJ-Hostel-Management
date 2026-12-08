"""Guest stay rows shared by the resident phone and the staff and gate routes."""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from typing import Literal
from pydantic import BaseModel, ConfigDict

from app.residents.guests.decisions import decision_summary
from app.residents.guests.identity import PRESENT_SQL
from app.shared.audit import record_audit
from app.shared.like import like_contains

GuestStatus = Literal["pending", "approved", "rejected", "cancelled", "departed"]
PaymentStatus = Literal["unpaid", "paid"]
DecisionRole = Literal["roommate", "provost"]
DecisionOutcome = Literal["approved", "rejected"]
GuestBucket = Literal[
    "pending",
    "upcoming",
    "expected",
    "not_expected",
    "in_hall",
    "should_have_left",
    "departed",
    "rejected",
    "cancelled",
]


class GuestStayDecisionBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: DecisionRole
    actor_user_id: str
    actor_name: str
    decision: DecisionOutcome
    decided_at: str
    note: str | None


class GuestStayBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    host_resident_id: str
    host_name: str
    host_room_label: str
    guest_name: str
    relation: str
    guest_start_date: str
    guest_end_date: str
    inclusive_days: int
    reason: str
    status: GuestStatus
    payment_status: PaymentStatus
    payment_note: str | None = None
    bucket: GuestBucket
    decision_note: str | None = None
    decided_by: str | None = None
    decisions: list[GuestStayDecisionBody]
    roommate_approval_required: bool
    waiting_on_roommate: bool
    waiting_on_provost: bool
    arrived_recorded_by: str | None = None
    departed_recorded_by: str | None = None
    payment_evidence_original_name: str | None = None
    payment_evidence_content_type: str | None = None
    payment_evidence_uploaded_at: str | None = None
    payment_evidence_uploaded_by: str | None = None
    guest_identity_provided: bool
    arrived_at: str | None = None
    departed_at: str | None = None
    created_at: str


class GuestStaySummaryBody(BaseModel):
    """List card; full detail is GuestStayBody on GET by id."""

    model_config = ConfigDict(extra="forbid")
    id: str
    guest_name: str
    host_name: str
    host_room_label: str
    guest_start_date: str
    guest_end_date: str
    status: GuestStatus
    payment_status: PaymentStatus
    bucket: GuestBucket
    guest_identity_provided: bool


class GuestStayPageBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    total: int
    limit: int
    offset: int
    items: list[GuestStaySummaryBody]


def inclusive_days(start_date: str, end_date: str) -> int:
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)
    return (end - start).days + 1


def derive_bucket(
    *,
    status: str,
    payment_status: str,
    start_date: str,
    end_date: str,
    arrived_at: str | None,
    departed_at: str | None,
    today: str,
) -> GuestBucket:
    if status == "pending":
        return "pending"
    if status == "rejected":
        return "rejected"
    if status == "cancelled":
        return "cancelled"
    if status == "departed" or departed_at is not None:
        return "departed"
    if arrived_at is None:
        if today < start_date:
            return "upcoming"
        if payment_status == "paid" and today <= end_date:
            return "expected"
        return "not_expected"
    if today <= end_date:
        return "in_hall"
    return "should_have_left"


def _bucket_sql(
    bucket: GuestBucket,
    today: str,
) -> tuple[str, list[object]]:
    """SQL predicate matching derive_bucket for one filter value.

    Staff list: bucket=in_hall is the dining set (in_hall + should_have_left).
    """
    approved_open = (
        "guest_stays.status = 'approved' "
        "AND guest_stays.departed_at IS NULL"
    )
    if bucket == "pending":
        return f"guest_stays.status = 'pending' AND {PRESENT_SQL}", []
    if bucket == "rejected":
        return "guest_stays.status = 'rejected'", []
    if bucket == "cancelled":
        return "guest_stays.status = 'cancelled'", []
    if bucket == "departed":
        return "guest_stays.status = 'departed'", []
    if bucket == "upcoming":
        return (
            f"{approved_open} "
            "AND guest_stays.arrived_at IS NULL "
            "AND ? < guest_stays.guest_start_date",
            [today],
        )
    if bucket == "expected":
        return (
            f"{approved_open} "
            "AND guest_stays.arrived_at IS NULL "
            "AND guest_stays.payment_status = 'paid' "
            "AND guest_stays.guest_start_date <= ? "
            "AND ? <= guest_stays.guest_end_date",
            [today, today],
        )
    if bucket == "not_expected":
        return (
            f"{approved_open} "
            "AND guest_stays.arrived_at IS NULL "
            "AND guest_stays.guest_start_date <= ? "
            "AND ("
            "guest_stays.payment_status != 'paid' "
            "OR guest_stays.guest_end_date < ?"
            ")",
            [today, today],
        )
    if bucket == "in_hall":
        # Dining set: arrived, not departed (includes should_have_left).
        return (
            f"{approved_open} AND guest_stays.arrived_at IS NOT NULL",
            [],
        )
    if bucket == "should_have_left":
        return (
            f"{approved_open} "
            "AND guest_stays.arrived_at IS NOT NULL "
            "AND guest_stays.guest_end_date < ?",
            [today],
        )
    raise AssertionError(f"unexpected guest bucket: {bucket}")


GuestPhase = Literal["upcoming", "past"]

# A stay is still ahead of the resident while it is waiting or approved, has not
# ended, and the guest has not left. Everything else (decided no, cancelled,
# finished, left, or past its end date) is past.
_OPEN_STAY_SQL = (
    "guest_stays.status IN ('pending', 'approved') "
    "AND guest_stays.departed_at IS NULL "
    "AND guest_stays.guest_end_date >= ?"
)


def _phase_sql(phase: GuestPhase, today: str) -> tuple[str, list[object]]:
    if phase == "upcoming":
        return _OPEN_STAY_SQL, [today]
    return f"NOT ({_OPEN_STAY_SQL})", [today]


def _list_filter_sql(
    *,
    host_resident_id: str | None,
    bucket: GuestBucket | None,
    include_terminal: bool,
    today: str,
    q: str | None = None,
    block_id: str | None = None,
    phase: GuestPhase | None = None,
) -> tuple[str, list[object]]:
    clauses: list[str] = []
    params: list[object] = []
    if phase is not None:
        clause, phase_params = _phase_sql(phase, today)
        clauses.append(clause)
        params.extend(phase_params)
    if host_resident_id is not None:
        clauses.append("guest_stays.host_resident_id = ?")
        params.append(host_resident_id)
    if bucket is not None:
        clause, bucket_params = _bucket_sql(bucket, today)
        clauses.append(clause)
        params.extend(bucket_params)
    elif not include_terminal:
        # Explicit bucket=cancelled|rejected opts in; default staff queue hides them.
        clauses.append("guest_stays.status NOT IN ('cancelled', 'rejected')")
    if q:
        clauses.append(
            "(lower(guest_stays.guest_name) LIKE ? ESCAPE '\\'"
            " OR lower(host.full_name) LIKE ? ESCAPE '\\'"
            " OR lower(rooms.label) LIKE ? ESCAPE '\\')"
        )
        pattern = like_contains(q.strip().lower())
        params.extend([pattern, pattern, pattern])
    if block_id is not None:
        clauses.append("rooms.block_id = ?")
        params.append(block_id)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    return where, params


_STAY_FROM = """
FROM guest_stays
JOIN users AS host ON host.id = guest_stays.host_resident_id
JOIN residents ON residents.user_id = guest_stays.host_resident_id
JOIN rooms ON rooms.id = residents.room_id
"""

_STAY_SELECT = """
SELECT
  guest_stays.id,
  guest_stays.host_resident_id,
  host.full_name AS host_name,
  rooms.label AS host_room_label,
  guest_stays.guest_name,
  guest_stays.relation,
  guest_stays.guest_start_date,
  guest_stays.guest_end_date,
  guest_stays.reason,
  guest_stays.status,
  guest_stays.payment_status,
  guest_stays.payment_note,
  guest_stays.decision_note,
  guest_stays.decided_by,
  guest_stays.arrived_recorded_by,
  guest_stays.departed_recorded_by,
  guest_stays.payment_evidence_original_name,
  guest_stays.payment_evidence_content_type,
  guest_stays.payment_evidence_uploaded_at,
  guest_stays.payment_evidence_uploaded_by,
  guest_stays.guest_identity_uploaded_at,
  guest_stays.arrived_at,
  guest_stays.departed_at,
  guest_stays.created_at
""" + _STAY_FROM


_SUMMARY_COLUMNS = """
  guest_stays.id,
  guest_stays.guest_name,
  host.full_name AS host_name,
  rooms.label AS host_room_label,
  guest_stays.guest_start_date,
  guest_stays.guest_end_date,
  guest_stays.status,
  guest_stays.payment_status,
  guest_stays.guest_identity_uploaded_at,
  guest_stays.arrived_at,
  guest_stays.departed_at
"""


def _body_from_row(
    row: sqlite3.Row,
    today: str,
    connection: sqlite3.Connection,
) -> GuestStayBody:
    start = row["guest_start_date"]
    end = row["guest_end_date"]
    summary = decision_summary(
        connection,
        guest_stay_id=row["id"],
        host_resident_id=row["host_resident_id"],
        status=row["status"],
    )
    return GuestStayBody(
        id=row["id"],
        host_resident_id=row["host_resident_id"],
        host_name=row["host_name"],
        host_room_label=row["host_room_label"],
        guest_name=row["guest_name"],
        relation=row["relation"],
        guest_start_date=start,
        guest_end_date=end,
        inclusive_days=inclusive_days(start, end),
        reason=row["reason"],
        status=row["status"],
        payment_status=row["payment_status"],
        payment_note=row["payment_note"],
        bucket=derive_bucket(
            status=row["status"],
            payment_status=row["payment_status"],
            start_date=start,
            end_date=end,
            arrived_at=row["arrived_at"],
            departed_at=row["departed_at"],
            today=today,
        ),
        decision_note=row["decision_note"],
        decided_by=row["decided_by"],
        decisions=[
            GuestStayDecisionBody.model_validate(item, from_attributes=True)
            for item in summary.decisions
        ],
        roommate_approval_required=summary.roommate_approval_required,
        waiting_on_roommate=summary.waiting_on_roommate,
        waiting_on_provost=summary.waiting_on_provost,
        arrived_recorded_by=row["arrived_recorded_by"],
        departed_recorded_by=row["departed_recorded_by"],
        payment_evidence_original_name=row["payment_evidence_original_name"],
        payment_evidence_content_type=row["payment_evidence_content_type"],
        payment_evidence_uploaded_at=row["payment_evidence_uploaded_at"],
        payment_evidence_uploaded_by=row["payment_evidence_uploaded_by"],
        guest_identity_provided=row["guest_identity_uploaded_at"] is not None,
        arrived_at=row["arrived_at"],
        departed_at=row["departed_at"],
        created_at=row["created_at"],
    )


def _summary_from_row(row: sqlite3.Row, today: str) -> GuestStaySummaryBody:
    start = row["guest_start_date"]
    end = row["guest_end_date"]
    return GuestStaySummaryBody(
        id=row["id"],
        guest_name=row["guest_name"],
        host_name=row["host_name"],
        host_room_label=row["host_room_label"],
        guest_start_date=start,
        guest_end_date=end,
        status=row["status"],
        payment_status=row["payment_status"],
        bucket=derive_bucket(
            status=row["status"],
            payment_status=row["payment_status"],
            start_date=start,
            end_date=end,
            arrived_at=row["arrived_at"],
            departed_at=row["departed_at"],
            today=today,
        ),
        guest_identity_provided=row["guest_identity_uploaded_at"] is not None,
    )


def list_awaiting_roommate_approval(
    connection: sqlite3.Connection,
    *,
    roommate_user_id: str,
    limit: int,
    offset: int,
    today: str,
) -> GuestStayPageBody:
    rows = connection.execute(
        """
        WITH my_hosts AS (
          SELECT
            host_resident.user_id AS host_resident_id,
            host.full_name AS host_name,
            rooms.label AS host_room_label
          FROM residents AS me
          JOIN users AS roommate_user
            ON roommate_user.id = me.user_id AND roommate_user.status = 'active'
          JOIN residents AS host_resident
            ON host_resident.room_id = me.room_id AND host_resident.user_id <> me.user_id
          JOIN users AS host ON host.id = host_resident.user_id
          JOIN rooms ON rooms.id = me.room_id
          WHERE me.user_id = ?
        ),
        matching AS (
          SELECT
            guest_stays.id,
            guest_stays.guest_name,
            my_hosts.host_name,
            my_hosts.host_room_label,
            guest_stays.guest_start_date,
            guest_stays.guest_end_date,
            guest_stays.status,
            guest_stays.payment_status,
            guest_stays.guest_identity_uploaded_at,
            guest_stays.arrived_at,
            guest_stays.departed_at,
            guest_stays.created_at
          FROM my_hosts
          JOIN guest_stays ON guest_stays.host_resident_id = my_hosts.host_resident_id
          WHERE guest_stays.status = 'pending'
            AND guest_stays.guest_identity_uploaded_at IS NOT NULL
            AND NOT EXISTS (
              SELECT 1
              FROM guest_stay_decisions
              WHERE guest_stay_id = guest_stays.id
                AND actor_user_id = ?
                AND role = 'roommate'
            )
        ),
        counted AS (
          SELECT COUNT(*) AS _total FROM matching
        ),
        paged AS (
          SELECT * FROM matching
          ORDER BY created_at DESC, id DESC
          LIMIT ? OFFSET ?
        )
        SELECT counted._total, paged.*
        FROM counted
        LEFT JOIN paged ON 1=1
        """,
        (roommate_user_id, roommate_user_id, limit, offset),
    ).fetchall()
    total = int(rows[0]["_total"]) if rows else 0
    return GuestStayPageBody(
        total=total,
        limit=limit,
        offset=offset,
        items=[_summary_from_row(row, today) for row in rows if row["id"] is not None],
    )


def load_guest_stay(
    connection: sqlite3.Connection,
    guest_stay_id: str,
    *,
    host_resident_id: str | None = None,
    today: str,
) -> GuestStayBody | None:
    clauses = ["guest_stays.id = ?"]
    params: list[object] = [guest_stay_id]
    if host_resident_id is not None:
        clauses.append("guest_stays.host_resident_id = ?")
        params.append(host_resident_id)
    row = connection.execute(
        f"{_STAY_SELECT} WHERE {' AND '.join(clauses)}",
        params,
    ).fetchone()
    if row is None:
        return None
    return _body_from_row(row, today, connection)


def list_guest_stays(
    connection: sqlite3.Connection,
    *,
    host_resident_id: str | None,
    limit: int,
    offset: int,
    today: str,
    bucket: GuestBucket | None = None,
    include_terminal: bool = True,
    q: str | None = None,
    block_id: str | None = None,
    phase: GuestPhase | None = None,
) -> GuestStayPageBody:
    where, params = _list_filter_sql(
        host_resident_id=host_resident_id,
        bucket=bucket,
        include_terminal=include_terminal,
        today=today,
        q=q,
        block_id=block_id,
        phase=phase,
    )
    if phase == "upcoming":
        order = "guest_stays.guest_start_date ASC, guest_stays.id ASC"
    elif phase == "past":
        order = "guest_stays.guest_end_date DESC, guest_stays.id DESC"
    else:
        order = "guest_stays.created_at DESC, guest_stays.id DESC"
    needs_joins = bool(q) or block_id is not None
    if needs_joins:
        rows = connection.execute(
            f"""
            WITH counted AS (
              SELECT COUNT(*) AS _total
              {_STAY_FROM}
              {where}
            ),
            paged AS (
              SELECT {_SUMMARY_COLUMNS}
              {_STAY_FROM}
              {where}
              ORDER BY {order}
              LIMIT ? OFFSET ?
            )
            SELECT counted._total, paged.*
            FROM counted
            LEFT JOIN paged ON 1=1
            """,
            [*params, *params, limit, offset],
        ).fetchall()
    else:
        rows = connection.execute(
            f"""
            WITH counted AS (
              SELECT COUNT(*) AS _total
              FROM guest_stays
              {where}
            ),
            paged AS (
              SELECT
                guest_stays.id,
                guest_stays.guest_name,
                host.full_name AS host_name,
                rooms.label AS host_room_label,
                guest_stays.guest_start_date,
                guest_stays.guest_end_date,
                guest_stays.status,
                guest_stays.payment_status,
                guest_stays.guest_identity_uploaded_at,
                guest_stays.arrived_at,
                guest_stays.departed_at
              FROM (
                SELECT guest_stays.*
                FROM guest_stays
                {where}
                ORDER BY {order}
                LIMIT ? OFFSET ?
              ) AS guest_stays
              JOIN users AS host ON host.id = guest_stays.host_resident_id
              JOIN residents ON residents.user_id = guest_stays.host_resident_id
              JOIN rooms ON rooms.id = residents.room_id
              ORDER BY {order}
            )
            SELECT counted._total, paged.*
            FROM counted
            LEFT JOIN paged ON 1=1
            """,
            [*params, *params, limit, offset],
        ).fetchall()
    total = int(rows[0]["_total"]) if rows else 0
    items = [_summary_from_row(row, today) for row in rows if row["id"] is not None]
    return GuestStayPageBody(
        total=total,
        limit=limit,
        offset=offset,
        items=items,
    )



def record_guest_stay(
    connection: sqlite3.Connection,
    occurred_at: str,
    actor_user_id: str,
    action: str,
    guest_stay_id: str,
    summary: str,
) -> None:
    record_audit(
        connection, occurred_at, actor_user_id, action, "guest_stay", guest_stay_id, summary
    )


def earliest_start_date(today: str, lead_days: int) -> str:
    return (date.fromisoformat(today) + timedelta(days=lead_days)).isoformat()
