"""Gate activity lines from exits, returns, and guest movements."""

from __future__ import annotations

import csv
import io
import sqlite3
from typing import Literal

from pydantic import BaseModel, ConfigDict

# Spreadsheet export stays bounded so a long gate night cannot stall the phone.
EXPORT_ROW_CAP = 10_000

GATE_ACTIVITY_CSV_HEADER = [
    "occurred_at",
    "event",
    "resident_name",
    "room_label",
    "guest_name",
    "host_name",
    "host_room_label",
]


class GateActivityItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event: Literal["exit", "return", "guest_arrival", "guest_departure"]
    occurred_at: str
    resident_name: str | None
    room_label: str | None
    guest_name: str | None
    host_name: str | None
    host_room_label: str | None


class GateActivityPage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    total: int
    limit: int
    offset: int
    items: list[GateActivityItem]


def normalize_qr_payload(qr_payload: str) -> str:
    text = qr_payload.strip()
    if text.startswith("bsj:v1:"):
        return text
    return f"bsj:v1:{text}"


_GATE_ACTIVITY_UNION = """
SELECT
  event,
  occurred_at,
  resident_name,
  room_label,
  guest_name,
  host_name,
  host_room_label,
  source_id
FROM (
  SELECT
    'exit' AS event,
    outings.exited_at AS occurred_at,
    users.full_name AS resident_name,
    rooms.label AS room_label,
    CAST(NULL AS TEXT) AS guest_name,
    CAST(NULL AS TEXT) AS host_name,
    CAST(NULL AS TEXT) AS host_room_label,
    outings.id AS source_id
  FROM outings
  JOIN residents ON residents.user_id = outings.resident_id
  JOIN users ON users.id = outings.resident_id
  JOIN rooms ON rooms.id = residents.room_id
  WHERE outings.exited_at IS NOT NULL
  UNION ALL
  SELECT
    'return',
    outings.returned_at,
    users.full_name,
    rooms.label,
    CAST(NULL AS TEXT),
    CAST(NULL AS TEXT),
    CAST(NULL AS TEXT),
    outings.id
  FROM outings
  JOIN residents ON residents.user_id = outings.resident_id
  JOIN users ON users.id = outings.resident_id
  JOIN rooms ON rooms.id = residents.room_id
  WHERE outings.returned_at IS NOT NULL
  UNION ALL
  SELECT
    'guest_arrival',
    guest_stays.arrived_at,
    CAST(NULL AS TEXT),
    CAST(NULL AS TEXT),
    guest_stays.guest_name,
    host.full_name,
    rooms.label,
    guest_stays.id
  FROM guest_stays
  JOIN users AS host ON host.id = guest_stays.host_resident_id
  JOIN residents ON residents.user_id = guest_stays.host_resident_id
  JOIN rooms ON rooms.id = residents.room_id
  WHERE guest_stays.arrived_at IS NOT NULL
  UNION ALL
  SELECT
    'guest_departure',
    guest_stays.departed_at,
    CAST(NULL AS TEXT),
    CAST(NULL AS TEXT),
    guest_stays.guest_name,
    host.full_name,
    rooms.label,
    guest_stays.id
  FROM guest_stays
  JOIN users AS host ON host.id = guest_stays.host_resident_id
  JOIN residents ON residents.user_id = guest_stays.host_resident_id
  JOIN rooms ON rooms.id = residents.room_id
  WHERE guest_stays.departed_at IS NOT NULL
)
"""


def _activity_where(
    *,
    q: str | None,
    event: Literal["exit", "return", "guest_arrival", "guest_departure"] | None,
    from_at: str | None,
    to_at: str | None,
) -> tuple[str, list[object]]:
    from app.shared.like import like_contains

    filters: list[str] = []
    params: list[object] = []
    if event is not None:
        filters.append("event = ?")
        params.append(event)
    if from_at is not None:
        filters.append("occurred_at >= ?")
        params.append(from_at)
    if to_at is not None:
        filters.append("occurred_at <= ?")
        params.append(to_at)
    if q is not None and q.strip():
        needle = like_contains(q.strip().lower())
        filters.append(
            """
            (
              lower(COALESCE(resident_name, '')) LIKE ? ESCAPE '\\'
              OR lower(COALESCE(room_label, '')) LIKE ? ESCAPE '\\'
              OR lower(COALESCE(guest_name, '')) LIKE ? ESCAPE '\\'
              OR lower(COALESCE(host_name, '')) LIKE ? ESCAPE '\\'
              OR lower(COALESCE(host_room_label, '')) LIKE ? ESCAPE '\\'
            )
            """
        )
        params.extend([needle, needle, needle, needle, needle])
    where = f"WHERE {' AND '.join(filters)}" if filters else ""
    return where, params


def _gate_activity_parts(
    *,
    q: str | None,
    event: Literal["exit", "return", "guest_arrival", "guest_departure"] | None,
    from_at: str | None,
    to_at: str | None,
    window: int | None,
) -> tuple[str, list[object], str, list[object]]:
    """Return (count_sql, count_params, page_union_sql, page_params)."""
    from app.shared.like import like_contains

    needle = like_contains(q.strip().lower()) if (q is not None and q.strip()) else None
    specs = (
        ("exit", "outings", "exited_at", False),
        ("return", "outings", "returned_at", False),
        ("guest_arrival", "guest_stays", "arrived_at", True),
        ("guest_departure", "guest_stays", "departed_at", True),
    )
    active = [s for s in specs if event is None or s[0] == event]

    count_parts: list[str] = []
    count_params: list[object] = []
    page_parts: list[str] = []
    page_params: list[object] = []

    for ev_name, table, ts_col, is_guest in active:
        conds = [f"{table}.{ts_col} IS NOT NULL"]
        b_params: list[object] = []
        if from_at is not None:
            conds.append(f"{table}.{ts_col} >= ?")
            b_params.append(from_at)
        if to_at is not None:
            conds.append(f"{table}.{ts_col} <= ?")
            b_params.append(to_at)
        uid_col = "host_resident_id" if is_guest else "resident_id"
        if needle is not None:
            if is_guest:
                conds.append(
                    """(
                      lower(guest_stays.guest_name) LIKE ? ESCAPE '\\'
                      OR lower(u.full_name) LIKE ? ESCAPE '\\'
                      OR lower(r.label) LIKE ? ESCAPE '\\'
                    )"""
                )
                b_params.extend([needle, needle, needle])
            else:
                conds.append(
                    """(
                      lower(u.full_name) LIKE ? ESCAPE '\\'
                      OR lower(r.label) LIKE ? ESCAPE '\\'
                    )"""
                )
                b_params.extend([needle, needle])
            joins_for_filter = (
                f"JOIN users AS u ON u.id = {table}.{uid_col} "
                f"JOIN residents AS res ON res.user_id = {table}.{uid_col} "
                f"JOIN rooms AS r ON r.id = res.room_id"
            )
            where_sql = " AND ".join(conds)
            count_parts.append(f"(SELECT COUNT(*) FROM {table} {joins_for_filter} WHERE {where_sql})")
            count_params.extend(b_params)
            if is_guest:
                page_parts.append(
                    f"""
                    SELECT '{ev_name}' AS event, {table}.{ts_col} AS occurred_at,
                           CAST(NULL AS TEXT) AS resident_name, CAST(NULL AS TEXT) AS room_label,
                           guest_stays.guest_name AS guest_name,
                           u.full_name AS host_name, r.label AS host_room_label,
                           {table}.id AS source_id
                    FROM {table} {joins_for_filter}
                    WHERE {where_sql}
                    """
                )
            else:
                page_parts.append(
                    f"""
                    SELECT '{ev_name}' AS event, {table}.{ts_col} AS occurred_at,
                           u.full_name AS resident_name, r.label AS room_label,
                           CAST(NULL AS TEXT) AS guest_name,
                           CAST(NULL AS TEXT) AS host_name, CAST(NULL AS TEXT) AS host_room_label,
                           {table}.id AS source_id
                    FROM {table} {joins_for_filter}
                    WHERE {where_sql}
                    """
                )
            page_params.extend(b_params)
        else:
            where_sql = " AND ".join(conds)
            count_parts.append(f"(SELECT COUNT(*) FROM {table} WHERE {where_sql})")
            count_params.extend(b_params)
            # Tie-safe timestamp cutoff: keeps every tie at the k-th timestamp
            # so the outer ORDER BY matches an unbounded union identically.
            if window is not None and window > 0:
                cutoff_sql = (
                    f" AND {table}.{ts_col} >= COALESCE(("
                    f"SELECT {ts_col} FROM {table} WHERE {where_sql} "
                    f"ORDER BY {ts_col} DESC LIMIT 1 OFFSET ?), '')"
                )
                cutoff_params = [*b_params, window - 1]
            else:
                cutoff_sql = ""
                cutoff_params = []
            guest_expr = "guest_stays.guest_name" if is_guest else "CAST(NULL AS TEXT)"
            is_g_val = "1" if is_guest else "0"
            page_parts.append(
                f"""
                SELECT '{ev_name}' AS event, {table}.{ts_col} AS occurred_at,
                       {table}.{uid_col} AS uid, {guest_expr} AS guest_name,
                       {table}.id AS source_id, {is_g_val} AS is_guest
                FROM {table}
                WHERE {where_sql}{cutoff_sql}
                """
            )
            page_params.extend(b_params)
            page_params.extend(cutoff_params)

    count_sql = " + ".join(count_parts)
    if needle is not None:
        page_union_sql = " UNION ALL ".join(page_parts)
    else:
        raw_union = " UNION ALL ".join(page_parts)
        page_union_sql = f"""
        SELECT ev.event, ev.occurred_at,
               CASE WHEN ev.is_guest = 0 THEN u.full_name END AS resident_name,
               CASE WHEN ev.is_guest = 0 THEN r.label END AS room_label,
               ev.guest_name,
               CASE WHEN ev.is_guest = 1 THEN u.full_name END AS host_name,
               CASE WHEN ev.is_guest = 1 THEN r.label END AS host_room_label,
               ev.source_id
        FROM ({raw_union}) AS ev
        JOIN users AS u ON u.id = ev.uid
        JOIN residents AS res ON res.user_id = ev.uid
        JOIN rooms AS r ON r.id = res.room_id
        """
    return count_sql, count_params, page_union_sql, page_params


def list_gate_activity(
    connection: sqlite3.Connection,
    *,
    limit: int,
    offset: int,
    q: str | None = None,
    event: Literal["exit", "return", "guest_arrival", "guest_departure"] | None = None,
    from_at: str | None = None,
    to_at: str | None = None,
) -> GateActivityPage:
    window = limit + offset if (limit + offset) > 0 else 1
    count_sql, count_params, page_union_sql, page_params = _gate_activity_parts(
        q=q, event=event, from_at=from_at, to_at=to_at, window=window
    )
    rows = connection.execute(
        f"""
        WITH counted AS (
          SELECT ({count_sql}) AS _total
        ),
        paged AS (
          SELECT * FROM ({page_union_sql})
          ORDER BY occurred_at DESC, event, COALESCE(resident_name, guest_name), source_id
          LIMIT ? OFFSET ?
        )
        SELECT counted._total, paged.*
        FROM counted
        LEFT JOIN paged ON 1=1
        """,
        (*count_params, *page_params, limit, offset),
    ).fetchall()
    total = int(rows[0]["_total"]) if rows else 0
    items = [
        GateActivityItem(
            event=row["event"],
            occurred_at=row["occurred_at"],
            resident_name=row["resident_name"],
            room_label=row["room_label"],
            guest_name=row["guest_name"],
            host_name=row["host_name"],
            host_room_label=row["host_room_label"],
        )
        for row in rows
        if row["event"] is not None
    ]
    return GateActivityPage(
        total=total,
        limit=limit,
        offset=offset,
        items=items,
    )


def _spreadsheet_cell(value: str) -> str:
    if value.startswith(("=", "+", "-", "@", "\t", "\r")):
        return "'" + value
    return value


def build_gate_activity_csv(
    connection: sqlite3.Connection,
    *,
    q: str | None = None,
    event: Literal["exit", "return", "guest_arrival", "guest_departure"] | None = None,
    from_at: str | None = None,
    to_at: str | None = None,
) -> str:
    _count_sql, _count_params, page_union_sql, page_params = _gate_activity_parts(
        q=q, event=event, from_at=from_at, to_at=to_at, window=EXPORT_ROW_CAP
    )
    rows = connection.execute(
        f"""
        SELECT * FROM ({page_union_sql})
        ORDER BY occurred_at DESC, event, COALESCE(resident_name, guest_name), source_id
        LIMIT ?
        """,
        (*page_params, EXPORT_ROW_CAP),
    ).fetchall()
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=GATE_ACTIVITY_CSV_HEADER, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(
            {
                key: _spreadsheet_cell("" if row[key] is None else str(row[key]))
                for key in GATE_ACTIVITY_CSV_HEADER
            }
        )
    return buffer.getvalue()
