"""Resident home and history assembly."""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.shared import clock
from app.shared.db import hall_settings
from app.residents.notifications.records import guest_stay_history_lines
from app.residents.outings.usable import find_usable_outing
from app.residents.permissions.records import PermissionBody, permission_from_row


class HistoryEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    event: Literal["exited", "returned"]
    place: str
    outing_id: str
    exited_at: str | None
    returned_at: str | None
    recorded_by: str


HistoryKind = Literal["all", "late_night", "home_going", "guest_stay", "outing"]


class HistoryItem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    kind: Literal["late_night", "home_going", "guest_stay", "outing"]
    place: str | None
    who: str | None
    started_at: str
    ended_at: str
    exit_recorded_by: str | None
    return_recorded_by: str | None
    unused: bool
    notice_kind: Literal[
        "guest_stay_decided",
        "guest_stay_roommate_decided",
        "guest_stay_roommate_recorded",
    ] | None = None
    host_name: str | None = None
    actor_name: str | None = None
    decision: Literal["approved", "rejected"] | None = None
    guest_stay_id: str | None = None


_HISTORY_EVENTS_SQL = """
SELECT event, place, exited_at, returned_at, outing_id, recorded_by
FROM (
  SELECT
    'exited' AS event,
    e.place AS place,
    e.exited_at AS exited_at,
    CAST(NULL AS TEXT) AS returned_at,
    e.id AS outing_id,
    exit_staff.full_name AS recorded_by
  FROM (
    SELECT id, place, exited_at, exit_recorded_by
    FROM outings
    WHERE resident_id = ? AND exited_at IS NOT NULL
    ORDER BY exited_at DESC, id DESC
    LIMIT 10
  ) AS e
  LEFT JOIN users AS exit_staff ON exit_staff.id = e.exit_recorded_by
  UNION ALL
  SELECT
    'returned',
    r.place,
    CAST(NULL AS TEXT),
    r.returned_at,
    r.id,
    return_staff.full_name
  FROM (
    SELECT id, place, returned_at, return_recorded_by
    FROM outings
    WHERE resident_id = ? AND returned_at IS NOT NULL
    ORDER BY returned_at DESC, id DESC
    LIMIT 10
  ) AS r
  LEFT JOIN users AS return_staff ON return_staff.id = r.return_recorded_by
)
"""


def hall_pass_outing_type(
    connection: sqlite3.Connection,
    resident_id: str,
    now: datetime,
    *,
    settings: sqlite3.Row | None = None,
    outing_rows: list[sqlite3.Row] | None = None,
    permission_rows: list[sqlite3.Row] | None = None,
) -> Literal["ordinary", "late_night", "home_going"] | None:
    """Type of the outing her QR is showing for now, or None when it is hidden."""
    lead = int((settings or hall_settings(connection))["permission_lead_minutes"])
    usable = find_usable_outing(
        connection,
        resident_id,
        now,
        lead,
        outing_rows=outing_rows,
        permission_rows=permission_rows,
    )
    if usable is None or not usable.is_open:
        return None
    return usable.outing_type


def load_live_permission_rows(
    connection: sqlite3.Connection, resident_id: str
) -> list[sqlite3.Row]:
    """Pending, approved, and in-use permissions for one resident, newest first."""
    return connection.execute(
        """
        SELECT
          permissions.id, permissions.type, permissions.status, permissions.short_place,
          permissions.destination_detail, permissions.address, permissions.reason,
          permissions.departure_at, permissions.expected_return_at, permissions.decision_note,
          permissions.decided_at, decider.full_name AS decided_by, permissions.created_at
        FROM permissions
        LEFT JOIN users AS decider ON decider.id = permissions.decided_by
        WHERE permissions.resident_id = ? AND permissions.status IN ('pending', 'approved', 'in_use')
        ORDER BY permissions.created_at DESC, permissions.id DESC
        """,
        (resident_id,),
    ).fetchall()


def active_permission(connection: sqlite3.Connection, resident_id: str) -> PermissionBody | None:
    row = connection.execute(
        """
        SELECT
          permissions.id, permissions.type, permissions.status, permissions.short_place,
          permissions.destination_detail, permissions.address, permissions.reason,
          permissions.departure_at, permissions.expected_return_at, permissions.decision_note,
          permissions.decided_at, decider.full_name AS decided_by, permissions.created_at
        FROM permissions
        LEFT JOIN users AS decider ON decider.id = permissions.decided_by
        WHERE permissions.resident_id = ? AND permissions.status IN ('pending', 'approved', 'in_use')
        ORDER BY permissions.created_at DESC, permissions.id DESC
        LIMIT 1
        """,
        (resident_id,),
    ).fetchone()
    if row is None:
        return None
    return permission_from_row(row)


def recent_history(connection: sqlite3.Connection, resident_id: str) -> list[HistoryEvent]:
    rows = connection.execute(
        f"""
        {_HISTORY_EVENTS_SQL}
        ORDER BY COALESCE(returned_at, exited_at) DESC,
          CASE event WHEN 'returned' THEN 0 ELSE 1 END, outing_id DESC
        LIMIT 10
        """,
        (resident_id, resident_id),
    ).fetchall()
    return [
        HistoryEvent(
            event=row["event"],
            place=row["place"],
            outing_id=row["outing_id"],
            exited_at=row["exited_at"],
            returned_at=row["returned_at"],
            recorded_by=row["recorded_by"],
        )
        for row in rows
    ]


def hall_day_bounds_instant(day: str, *, end: bool) -> str:
    year, month, day_number = (int(part) for part in day.split("-"))
    if end:
        local = datetime(year, month, day_number, 23, 59, 59, tzinfo=clock.HALL_ZONE)
    else:
        local = datetime(year, month, day_number, 0, 0, 0, tzinfo=clock.HALL_ZONE)
    return clock.format_instant(local)


def _history_day_filter(
    start_expr: str,
    end_expr: str,
    *,
    on_low: str | None,
    on_high: str | None,
    first_low: str | None,
    last_high: str | None,
) -> tuple[str, list[str]]:
    """WHERE fragment and params for the hall-day filters.

    The bounds are strings in the source's own domain: UTC instants for
    outings and permissions, hall dates for guest stays. A row's hall span
    swaps when its end precedes its start, so each filter accepts either
    ordering rather than assuming the start comes first.
    """
    fragments: list[str] = []
    params: list[str] = []
    if on_low is not None and on_high is not None:
        fragments.append(
            f"((({start_expr}) < ? AND ({end_expr}) >= ?)"
            f" OR (({end_expr}) < ? AND ({start_expr}) >= ?))"
        )
        params.extend([on_high, on_low, on_high, on_low])
    range_parts: list[str] = []
    if first_low is not None:
        range_parts.append(f"(({start_expr}) >= ? OR ({end_expr}) >= ?)")
        params.extend([first_low, first_low])
    if last_high is not None:
        range_parts.append(f"(({start_expr}) < ? OR ({end_expr}) < ?)")
        params.extend([last_high, last_high])
    if range_parts:
        fragments.append("(" + " AND ".join(range_parts) + ")")
    if not fragments:
        return "", []
    return " AND ".join(fragments), params


def _history_cursor_filter(
    end_expr: str, id_expr: str, after: tuple[str, str] | None
) -> tuple[str, list[str]]:
    """WHERE fragment and params for the (ended_at, id) cursor."""
    if after is None:
        return "", []
    ended_at, item_id = after
    return (
        f"(({end_expr}) < ? OR (({end_expr}) = ? AND ({id_expr}) < ?))",
        [ended_at, ended_at, item_id],
    )


def _history_day_cursor_filter(
    end_date_expr: str,
    id_expr: str,
    *,
    day: str,
    is_day_end: bool,
    item_id: str,
) -> tuple[str, list[str]]:
    """Cursor for a source whose ended_at is the end of a hall day.

    The stay's ended_at is the last instant of its end date, so it is
    before the cursor exactly when its end date is before the cursor's
    hall day, or the same day when the cursor itself is a day end and
    the id sorts below it.
    """
    if is_day_end:
        return (
            f"(({end_date_expr}) < ? OR (({end_date_expr}) = ? AND ({id_expr}) < ?))",
            [day, day, item_id],
        )
    return f"(({end_date_expr}) < ?)", [day]


_OUTING_STARTED = """CASE
    WHEN outings.exited_at IS NOT NULL AND outings.returned_at IS NOT NULL
    THEN outings.exited_at ELSE outings.starts_at END"""
_OUTING_ENDED = """CASE
    WHEN outings.exited_at IS NOT NULL AND outings.returned_at IS NOT NULL
    THEN outings.returned_at ELSE outings.expected_return_at END"""


def history_items(
    connection: sqlite3.Connection,
    resident_id: str,
    *,
    now_text: str,
    today: str,
    kind: HistoryKind | None = None,
    on: date | None = None,
    from_day: date | None = None,
    to_day: date | None = None,
    after: tuple[str, str] | None = None,
    limit: int | None = None,
) -> list[HistoryItem]:
    """Finished and unused history, newest ended_at first.

    The kind, hall-day, and cursor filters run in SQL, and each source
    reads at most one page plus one row, so the caller can tell whether
    another page follows. The merged rows keep the same order and the
    same (ended_at, id) cursor the in-memory version produced.
    """
    fetch = limit + 1 if limit is not None else None
    if on is not None:
        on_low = hall_day_bounds_instant(on.isoformat(), end=False)
        on_high = hall_day_bounds_instant(
            (on + timedelta(days=1)).isoformat(), end=False
        )
        day_on_low = on.isoformat()
        day_on_high = (on + timedelta(days=1)).isoformat()
    else:
        on_low = on_high = day_on_low = day_on_high = None
    if from_day is not None:
        first_low = hall_day_bounds_instant(from_day.isoformat(), end=False)
        day_first_low = from_day.isoformat()
    else:
        first_low = day_first_low = None
    if to_day is not None:
        last_high = hall_day_bounds_instant(
            (to_day + timedelta(days=1)).isoformat(), end=False
        )
        day_last_high = (to_day + timedelta(days=1)).isoformat()
    else:
        last_high = day_last_high = None
    if after is not None:
        cursor_day = clock.hall_calendar_date(after[0]).isoformat()
        cursor_is_day_end = after[0] == hall_day_bounds_instant(cursor_day, end=True)
    else:
        cursor_day = cursor_is_day_end = None

    items: list[HistoryItem] = []
    if kind is None or kind == "all" or kind == "outing":
        day_sql, day_params = _history_day_filter(
            _OUTING_STARTED,
            _OUTING_ENDED,
            on_low=on_low,
            on_high=on_high,
            first_low=first_low,
            last_high=last_high,
        )
        cursor_sql, cursor_params = _history_cursor_filter(
            _OUTING_ENDED, "outings.id", after
        )
        conditions = [
            "outings.resident_id = ?",
            "outings.type = 'ordinary'",
            """(
            outings.status = 'cancelled'
            OR (
              outings.exited_at IS NULL
              AND outings.returned_at IS NULL
              AND outings.starts_at IS NOT NULL
              AND outings.expected_return_at < ?
            )
            OR (
              outings.exited_at IS NOT NULL
              AND outings.returned_at IS NOT NULL
            )
          )""",
        ]
        params: list = [resident_id, now_text]
        if day_sql:
            conditions.append(f"({day_sql})")
            params.extend(day_params)
        if cursor_sql:
            conditions.append(f"({cursor_sql})")
            params.extend(cursor_params)
        sql = f"""
        SELECT
          outings.id,
          outings.place,
          {_OUTING_STARTED} AS started_at,
          {_OUTING_ENDED} AS ended_at,
          outings.exited_at,
          outings.returned_at,
          exit_staff.full_name AS exit_recorded_by,
          return_staff.full_name AS return_recorded_by
        FROM outings
        LEFT JOIN users AS exit_staff ON exit_staff.id = outings.exit_recorded_by
        LEFT JOIN users AS return_staff ON return_staff.id = outings.return_recorded_by
        WHERE {" AND ".join(conditions)}
        ORDER BY ended_at DESC, outings.id DESC
        """
        if fetch is not None:
            sql += " LIMIT ?"
            params.append(fetch)
        outings = connection.execute(sql, params).fetchall()
        for row in outings:
            finished = row["exited_at"] is not None and row["returned_at"] is not None
            items.append(
                HistoryItem(
                    id=row["id"],
                    kind="outing",
                    place=row["place"],
                    who=None,
                    started_at=row["started_at"],
                    ended_at=row["ended_at"],
                    exit_recorded_by=row["exit_recorded_by"] if finished else None,
                    return_recorded_by=row["return_recorded_by"] if finished else None,
                    unused=not finished,
                )
            )

    if kind is None or kind == "all" or kind in ("late_night", "home_going"):
        day_sql, day_params = _history_day_filter(
            "permissions.departure_at",
            "permissions.expected_return_at",
            on_low=on_low,
            on_high=on_high,
            first_low=first_low,
            last_high=last_high,
        )
        cursor_sql, cursor_params = _history_cursor_filter(
            "permissions.expected_return_at", "permissions.id", after
        )
        conditions = [
            "permissions.resident_id = ?",
            """(
            permissions.status IN ('completed', 'cancelled', 'rejected')
            OR (
              permissions.status IN ('approved', 'expired')
              AND permissions.expected_return_at < ?
            )
          )""",
        ]
        params = [resident_id, now_text]
        if kind in ("late_night", "home_going"):
            conditions.append("permissions.type = ?")
            params.append(kind)
        if day_sql:
            conditions.append(f"({day_sql})")
            params.extend(day_params)
        if cursor_sql:
            conditions.append(f"({cursor_sql})")
            params.extend(cursor_params)
        limit_sql = " LIMIT ?" if fetch is not None else ""
        if fetch is not None:
            params.append(fetch)
        sql = f"""
        SELECT
          p.id,
          p.type AS kind,
          p.short_place AS place,
          p.departure_at AS started_at,
          p.expected_return_at AS ended_at,
          p.status,
          exit_staff.full_name AS exit_recorded_by,
          return_staff.full_name AS return_recorded_by
        FROM (
          SELECT
            permissions.id,
            permissions.type,
            permissions.short_place,
            permissions.departure_at,
            permissions.expected_return_at,
            permissions.status
          FROM permissions
          WHERE {" AND ".join(conditions)}
          ORDER BY permissions.expected_return_at DESC, permissions.id DESC{limit_sql}
        ) AS p
        LEFT JOIN outings ON p.status = 'completed' AND outings.id = (
          SELECT o.id
          FROM outings AS o
          WHERE o.permission_id = p.id
            AND o.exited_at IS NOT NULL
            AND o.returned_at IS NOT NULL
          ORDER BY o.returned_at DESC, o.id DESC
          LIMIT 1
        )
        LEFT JOIN users AS exit_staff ON exit_staff.id = outings.exit_recorded_by
        LEFT JOIN users AS return_staff ON return_staff.id = outings.return_recorded_by
        ORDER BY ended_at DESC, p.id DESC
        """
        permissions = connection.execute(sql, params).fetchall()
        for row in permissions:
            completed = row["status"] == "completed"
            items.append(
                HistoryItem(
                    id=row["id"],
                    kind=row["kind"],
                    place=row["place"],
                    who=None,
                    started_at=row["started_at"],
                    ended_at=row["ended_at"],
                    exit_recorded_by=row["exit_recorded_by"] if completed else None,
                    return_recorded_by=row["return_recorded_by"] if completed else None,
                    unused=not completed,
                )
            )

    if kind is None or kind == "all" or kind == "guest_stay":
        day_sql, day_params = _history_day_filter(
            "guest_stays.guest_start_date",
            "guest_stays.guest_end_date",
            on_low=day_on_low,
            on_high=day_on_high,
            first_low=day_first_low,
            last_high=day_last_high,
        )
        if after is not None:
            cursor_sql, cursor_params = _history_day_cursor_filter(
                "guest_stays.guest_end_date",
                "guest_stays.id",
                day=cursor_day,
                is_day_end=cursor_is_day_end,
                item_id=after[1],
            )
        else:
            cursor_sql, cursor_params = "", []
        conditions = [
            "guest_stays.host_resident_id = ?",
            """(
            guest_stays.status IN ('departed', 'rejected', 'cancelled')
            OR (
              guest_stays.status = 'approved'
              AND guest_stays.arrived_at IS NULL
              AND guest_stays.guest_end_date < ?
            )
          )""",
        ]
        params = [resident_id, today]
        if day_sql:
            conditions.append(f"({day_sql})")
            params.extend(day_params)
        if cursor_sql:
            conditions.append(f"({cursor_sql})")
            params.extend(cursor_params)
        sql = f"""
        SELECT id, guest_name, guest_start_date, guest_end_date, status
        FROM guest_stays
        WHERE {" AND ".join(conditions)}
        ORDER BY guest_end_date DESC, id DESC
        """
        if fetch is not None:
            sql += " LIMIT ?"
            params.append(fetch)
        stays = connection.execute(sql, params).fetchall()
        for row in stays:
            items.append(
                HistoryItem(
                    id=row["id"],
                    kind="guest_stay",
                    place=None,
                    who=row["guest_name"],
                    started_at=hall_day_bounds_instant(row["guest_start_date"], end=False),
                    ended_at=hall_day_bounds_instant(row["guest_end_date"], end=True),
                    exit_recorded_by=None,
                    return_recorded_by=None,
                    unused=row["status"] != "departed",
                )
            )
        notice_where, notice_params = "", []
        if day_sql or cursor_sql:
            notice_parts = []
            if day_sql:
                notice_parts.append(f"({day_sql})")
                notice_params.extend(day_params)
            if cursor_sql:
                notice_cursor_sql, notice_cursor_params = _history_day_cursor_filter(
                    "guest_stays.guest_end_date",
                    "notes.id",
                    day=cursor_day,
                    is_day_end=cursor_is_day_end,
                    item_id=after[1],
                )
                notice_parts.append(f"({notice_cursor_sql})")
                notice_params.extend(notice_cursor_params)
            notice_where = " AND ".join(notice_parts)
        for line in guest_stay_history_lines(
            connection,
            resident_id,
            where=notice_where,
            params=tuple(notice_params),
            limit=fetch,
        ):
            items.append(
                HistoryItem(
                    id=line.id,
                    kind="guest_stay",
                    place=None,
                    who=line.guest_name,
                    started_at=hall_day_bounds_instant(line.guest_start_date, end=False),
                    ended_at=hall_day_bounds_instant(line.guest_end_date, end=True),
                    exit_recorded_by=None,
                    return_recorded_by=None,
                    unused=False,
                    notice_kind=line.notice_kind,
                    host_name=line.host_name,
                    actor_name=line.actor_name,
                    decision=line.decision,
                    guest_stay_id=line.guest_stay_id,
                )
            )
    items.sort(key=lambda item: (item.ended_at, item.id), reverse=True)
    return items
