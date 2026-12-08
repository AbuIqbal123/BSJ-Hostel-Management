"""Guardian SMS log list queries for the hall office."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Literal

from app.shared.inbox import hall_day_bounds
from app.shared.like import like_contains

NoticeType = Literal[
    "late_notice",
    "return_notice",
    "third_late",
    "permission_approved",
    "guest_digest",
]
SmsStatus = Literal["sent", "failed"]


def list_sms_rows(
    connection: sqlite3.Connection,
    *,
    q: str | None,
    notice_type: NoticeType | None,
    status: SmsStatus | None,
    from_day: date | None,
    to_day: date | None,
    limit: int,
    offset: int,
) -> tuple[int, list[sqlite3.Row]]:
    filters: list[str] = []
    params: list[object] = []
    if notice_type is not None:
        filters.append("guardian_messages.notice_type = ?")
        params.append(notice_type)
    if status is not None:
        filters.append("guardian_messages.status = ?")
        params.append(status)
    if q is not None and q.strip():
        needle = like_contains(q.strip().lower())
        filters.append(
            """
            (
              lower(users.full_name) LIKE ? ESCAPE '\\'
              OR lower(guardian_messages.recipient_phone) LIKE ? ESCAPE '\\'
              OR lower(guardian_messages.body) LIKE ? ESCAPE '\\'
            )
            """
        )
        params.extend([needle, needle, needle])
    start, end = hall_day_bounds(from_day, to_day)
    if start:
        filters.append("guardian_messages.created_at >= ?")
        params.append(start)
    if end:
        filters.append("guardian_messages.created_at <= ?")
        params.append(end)
    has_q = q is not None and bool(q.strip())
    where = (" WHERE " + " AND ".join(filters)) if filters else ""
    if has_q:
        rows = connection.execute(
            f"""
            WITH counted AS (
              SELECT COUNT(*) AS _total
              FROM guardian_messages
              LEFT JOIN users ON users.id = guardian_messages.resident_id
              {where}
            ),
            paged AS (
              SELECT
                guardian_messages.id,
                guardian_messages.outing_id,
                guardian_messages.resident_id,
                users.full_name AS resident_name,
                guardian_messages.notice_type,
                guardian_messages.recipient_phone,
                guardian_messages.body,
                guardian_messages.status,
                guardian_messages.created_at
              FROM guardian_messages
              LEFT JOIN users ON users.id = guardian_messages.resident_id
              {where}
              ORDER BY guardian_messages.created_at DESC, guardian_messages.id DESC
              LIMIT ? OFFSET ?
            )
            SELECT counted._total, paged.*
            FROM counted
            LEFT JOIN paged ON 1=1
            """,
            (*params, *params, limit, offset),
        ).fetchall()
    else:
        rows = connection.execute(
            f"""
            WITH counted AS (
              SELECT COUNT(*) AS _total
              FROM guardian_messages
              {where}
            ),
            paged AS (
              SELECT
                guardian_messages.id,
                guardian_messages.outing_id,
                guardian_messages.resident_id,
                users.full_name AS resident_name,
                guardian_messages.notice_type,
                guardian_messages.recipient_phone,
                guardian_messages.body,
                guardian_messages.status,
                guardian_messages.created_at
              FROM (
                SELECT *
                FROM guardian_messages
                {where}
                ORDER BY guardian_messages.created_at DESC, guardian_messages.id DESC
                LIMIT ? OFFSET ?
              ) AS guardian_messages
              LEFT JOIN users ON users.id = guardian_messages.resident_id
              ORDER BY guardian_messages.created_at DESC, guardian_messages.id DESC
            )
            SELECT counted._total, paged.*
            FROM counted
            LEFT JOIN paged ON 1=1
            """,
            (*params, *params, limit, offset),
        ).fetchall()
    total = int(rows[0]["_total"]) if rows else 0
    return total, [row for row in rows if row["id"] is not None]
