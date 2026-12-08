"""Permission rows shared by the resident phone and the warden queue."""

from __future__ import annotations

import sqlite3
from datetime import timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.residents.permissions.transitions import expire_permissions
from app.shared import clock
from app.shared.audit import record_audit, record_audits
from app.shared.like import like_contains

# Submit allows this much clock skew. A pending permission is not expired until
# its departure is past the same window, so a just-accepted request can still be cancelled.
DEPARTURE_PAST_SKEW = timedelta(minutes=5)

PermissionType = Literal["late_night", "home_going"]
PermissionStatus = Literal[
    "pending",
    "approved",
    "rejected",
    "cancelled",
    "in_use",
    "completed",
    "expired",
]


class PermissionBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    permission_type: PermissionType
    status: PermissionStatus
    short_place: str
    destination_detail: str | None
    address: str | None
    reason: str
    departure_at: str
    expected_return_at: str
    decision_note: str | None
    decided_at: str | None
    decided_by: str | None
    created_at: str


class PermissionReviewBody(PermissionBody):
    resident_id: str
    resident_name: str
    room_label: str


class PermissionPageBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    total: int
    limit: int
    offset: int
    items: list[PermissionBody]


class PermissionReviewPageBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    total: int
    limit: int
    offset: int
    items: list[PermissionReviewBody]


_PERMISSION_COLUMNS = """
  permissions.id,
  permissions.type,
  permissions.status,
  permissions.short_place,
  permissions.destination_detail,
  permissions.address,
  permissions.reason,
  permissions.departure_at,
  permissions.expected_return_at,
  permissions.decision_note,
  permissions.decided_at,
  permissions.created_at
"""

_REVIEW_SELECT = f"""
SELECT
  {_PERMISSION_COLUMNS},
  permissions.resident_id,
  users.full_name AS resident_name,
  rooms.label AS room_label,
  decider.full_name AS decided_by
FROM permissions
JOIN residents ON residents.user_id = permissions.resident_id
JOIN users ON users.id = permissions.resident_id
JOIN rooms ON rooms.id = residents.room_id
LEFT JOIN users AS decider ON decider.id = permissions.decided_by
"""


def permission_from_row(row: sqlite3.Row) -> PermissionBody:
    return PermissionBody(
        id=row["id"],
        permission_type=row["type"],
        status=row["status"],
        short_place=row["short_place"],
        destination_detail=row["destination_detail"],
        address=row["address"],
        reason=row["reason"],
        departure_at=row["departure_at"],
        expected_return_at=row["expected_return_at"],
        decision_note=row["decision_note"],
        decided_at=row["decided_at"],
        decided_by=row["decided_by"],
        created_at=row["created_at"],
    )


def review_from_row(row: sqlite3.Row) -> PermissionReviewBody:
    return PermissionReviewBody(
        **permission_from_row(row).model_dump(),
        resident_id=row["resident_id"],
        resident_name=row["resident_name"],
        room_label=row["room_label"],
    )


def record_permission(
    connection: sqlite3.Connection,
    when: str,
    actor_user_id: str | None,
    action: str,
    permission_id: str,
    summary: str,
) -> None:
    record_audit(connection, when, actor_user_id, action, "permission", permission_id, summary)


def expire_passed_permissions(
    connection: sqlite3.Connection,
    now_text: str,
    *,
    resident_id: str | None = None,
    permission_id: str | None = None,
) -> int:
    """Mark unused permissions whose window has passed as expired.

    An approved permission expires when its expected return has passed.
    A pending late-night, or a pending home-going that spans hall days, expires
    when its departure is past the submit clock skew. A same-day home-going that
    is still waiting expires at the end of that hall day (its expected return).
    Expired waiting rows keep no decider.
    """
    pending_cutoff = clock.format_instant(
        clock.parse_instant(now_text) - DEPARTURE_PAST_SKEW
    )
    rows = expire_permissions(
        connection,
        now_text=now_text,
        pending_cutoff=pending_cutoff,
        resident_id=resident_id,
        permission_id=permission_id,
    )
    record_audits(
        connection,
        [
            (
                now_text,
                None,
                "permission.expired",
                "permission",
                row["id"],
                (
                    f"{'An approved' if row['decided_by'] is not None else 'A pending'} "
                    f"{'late-night' if row['type'] == 'late_night' else 'home-going'} "
                    f"permission for {row['short_place']} expired unused."
                ),
            )
            for row in rows
        ],
    )
    return len(rows)


def load_permission(connection: sqlite3.Connection, permission_id: str) -> PermissionBody:
    row = connection.execute(
        f"""
        SELECT {_PERMISSION_COLUMNS}, decider.full_name AS decided_by
        FROM permissions
        LEFT JOIN users AS decider ON decider.id = permissions.decided_by
        WHERE permissions.id = ?
        """,
        (permission_id,),
    ).fetchone()
    if row is None:
        raise LookupError(permission_id)
    return permission_from_row(row)


def load_review(connection: sqlite3.Connection, permission_id: str) -> PermissionReviewBody | None:
    row = connection.execute(
        _REVIEW_SELECT + " WHERE permissions.id = ?",
        (permission_id,),
    ).fetchone()
    if row is None:
        return None
    return review_from_row(row)


def list_reviews(
    connection: sqlite3.Connection,
    *,
    resident_id: str | None,
    status: str | None,
    limit: int,
    offset: int,
    permission_type: str | None = None,
    block_id: str | None = None,
    created_from: str | None = None,
    created_to: str | None = None,
    order: Literal["newest", "oldest", "departure"] = "newest",
    q: str | None = None,
) -> PermissionReviewPageBody:
    clauses: list[str] = []
    params: list[str] = []
    if resident_id is not None:
        clauses.append("permissions.resident_id = ?")
        params.append(resident_id)
    if status is not None:
        clauses.append("permissions.status = ?")
        params.append(status)
    if permission_type is not None:
        clauses.append("permissions.type = ?")
        params.append(permission_type)
    if block_id is not None:
        clauses.append("rooms.block_id = ?")
        params.append(block_id)
    if created_from is not None:
        clauses.append("permissions.created_at >= ?")
        params.append(created_from)
    if created_to is not None:
        clauses.append("permissions.created_at <= ?")
        params.append(created_to)
    if q:
        clauses.append(
            "(lower(users.full_name) LIKE ? ESCAPE '\\'"
            " OR lower(rooms.label) LIKE ? ESCAPE '\\')"
        )
        pattern = like_contains(q.strip().lower())
        params.extend([pattern, pattern])
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    if order == "departure":
        order_by = "permissions.departure_at ASC, permissions.id ASC"
    else:
        direction = "ASC" if order == "oldest" else "DESC"
        order_by = f"permissions.created_at {direction}, permissions.id {direction}"
    has_res_filter = block_id is not None or bool(q)
    res_joins = (
        """
        JOIN residents ON residents.user_id = permissions.resident_id
        JOIN users ON users.id = permissions.resident_id
        JOIN rooms ON rooms.id = residents.room_id
        """
        if has_res_filter
        else ""
    )
    paged_sql = (
        f"""
        {_PERMISSION_COLUMNS},
        permissions.resident_id,
        users.full_name AS resident_name,
        rooms.label AS room_label,
        decider.full_name AS decided_by
        FROM permissions
        {res_joins}
        LEFT JOIN users AS decider ON decider.id = permissions.decided_by
        {where}
        ORDER BY {order_by}
        LIMIT ? OFFSET ?
        """
        if has_res_filter
        else f"""
        permissions.id,
        permissions.type,
        permissions.status,
        permissions.short_place,
        permissions.destination_detail,
        permissions.address,
        permissions.reason,
        permissions.departure_at,
        permissions.expected_return_at,
        permissions.decision_note,
        permissions.decided_at,
        permissions.created_at,
        permissions.resident_id,
        users.full_name AS resident_name,
        rooms.label AS room_label,
        decider.full_name AS decided_by
        FROM (
          SELECT permissions.*
          FROM permissions
          {where}
          ORDER BY {order_by}
          LIMIT ? OFFSET ?
        ) AS permissions
        JOIN residents ON residents.user_id = permissions.resident_id
        JOIN users ON users.id = permissions.resident_id
        JOIN rooms ON rooms.id = residents.room_id
        LEFT JOIN users AS decider ON decider.id = permissions.decided_by
        ORDER BY {order_by}
        """
    )
    rows = connection.execute(
        f"""
        WITH counted AS (
          SELECT COUNT(*) AS _total
          FROM permissions
          {res_joins}
          {where}
        ),
        paged AS (
          SELECT {paged_sql}
        )
        SELECT counted._total, paged.*
        FROM counted
        LEFT JOIN paged ON 1=1
        """,
        [*params, *params, limit, offset],
    ).fetchall()
    total = int(rows[0]["_total"]) if rows else 0
    return PermissionReviewPageBody(
        total=total,
        limit=limit,
        offset=offset,
        items=[review_from_row(row) for row in rows if row["id"] is not None],
    )


def list_own(
    connection: sqlite3.Connection,
    *,
    resident_id: str,
    status: str | None,
    limit: int,
    offset: int,
) -> PermissionPageBody:
    clauses = ["permissions.resident_id = ?"]
    params: list[object] = [resident_id]
    if status is not None:
        clauses.append("permissions.status = ?")
        params.append(status)
    where = "WHERE " + " AND ".join(clauses)
    rows = connection.execute(
        f"""
        WITH counted AS (
          SELECT COUNT(*) AS _total
          FROM permissions
          {where}
        ),
        paged AS (
          SELECT
            permissions.id,
            permissions.type,
            permissions.status,
            permissions.short_place,
            permissions.destination_detail,
            permissions.address,
            permissions.reason,
            permissions.departure_at,
            permissions.expected_return_at,
            permissions.decision_note,
            permissions.decided_at,
            permissions.created_at,
            decider.full_name AS decided_by
          FROM (
            SELECT permissions.*
            FROM permissions
            {where}
            ORDER BY permissions.created_at DESC, permissions.id DESC
            LIMIT ? OFFSET ?
          ) AS permissions
          LEFT JOIN users AS decider ON decider.id = permissions.decided_by
          ORDER BY permissions.created_at DESC, permissions.id DESC
        )
        SELECT counted._total, paged.*
        FROM counted
        LEFT JOIN paged ON 1=1
        """,
        [*params, *params, limit, offset],
    ).fetchall()
    total = int(rows[0]["_total"]) if rows else 0
    return PermissionPageBody(
        total=total,
        limit=limit,
        offset=offset,
        items=[permission_from_row(row) for row in rows if row["id"] is not None],
    )
