"""Outing rows and the hall-pass window, shared by resident, gate, and register routes."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.shared import clock
from app.residents.outings.transitions import move_outings
from app.shared.audit import record_audit, record_audits


class UpcomingOuting(BaseModel):
    """A planned ordinary outing still in the future, for the home list."""

    model_config = ConfigDict(extra="forbid")
    id: str
    place: str
    starts_at: str | None
    expected_return_at: str
    can_modify: bool


class OutingBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    permission_id: str | None
    outing_type: Literal["ordinary", "late_night", "home_going"]
    status: Literal["planned", "outside", "returned", "cancelled"]
    place: str
    starts_at: str | None
    qr_visible: bool
    qr_visible_from: str | None
    qr_visible_until: str | None
    expected_return_at: str
    grace_ends_at: str
    exited_at: str | None
    exit_recorded_by_name: str | None
    returned_at: str | None
    return_recorded_by_name: str | None
    lateness: Literal["on_time", "late"]
    created_at: str


def outing_lateness(
    status: str, grace_ends_at: str, *, now_text: str | None = None
) -> Literal["on_time", "late"]:
    current = now_text if now_text is not None else clock.format_instant(clock.utc_now())
    if status == "outside" and current > grace_ends_at:
        return "late"
    return "on_time"


# One owner for "a late outing": still outside past grace, or returned
# after grace. The now half takes one `now_text` parameter; the past half
# takes none. The register late list, the third-late count, and the late
# inbox writer all use these, so the three agree on what counts as late.
LATE_NOW_CLAUSE = "(outings.status = 'outside' AND outings.grace_ends_at < ?)"
LATE_PAST_CLAUSE = "(outings.status = 'returned' AND outings.returned_at > outings.grace_ends_at)"
LATE_OUTING_CLAUSE = f"({LATE_NOW_CLAUSE} OR {LATE_PAST_CLAUSE})"


_QR_LEAD = timedelta(minutes=30)


def qr_window(
    *,
    outing_type: str,
    status: str,
    starts_at: str | None,
    expected_return_at: str,
    exited_at: str | None,
    now: datetime,
    hall_date: str | None = None,
) -> tuple[bool, str | None, str | None]:
    """QR show window for one outing.

    An ordinary outing opens 30 minutes before starts_at. A planned outing
    closes at expected_return_at. An outside outing of any type stays open
    until the return scan. A permission has no plan row until the gate scan;
    its window is in usable.py. Older ordinary plans with no starts_at stay
    open for their hall day until the expected return (same as usable.py).
    """
    if status == "outside" and not (outing_type == "ordinary" and starts_at is not None):
        return True, exited_at, None
    if outing_type != "ordinary":
        return False, None, None
    if starts_at is None:
        if status == "outside":
            return True, None, None
        if status != "planned":
            return False, None, expected_return_at
        if now >= clock.parse_instant(expected_return_at):
            return False, None, expected_return_at
        today = clock.hall_local_date(now)
        if hall_date is not None and hall_date != today:
            return False, None, expected_return_at
        if hall_date is None and clock.hall_local_date(clock.parse_instant(expected_return_at)) != today:
            return False, None, expected_return_at
        return True, None, expected_return_at
    start = clock.parse_instant(starts_at)
    visible_from = clock.format_instant(start - _QR_LEAD)
    if status == "outside":
        return True, visible_from, None
    visible_until = expected_return_at
    if status != "planned":
        return False, visible_from, visible_until
    if now >= clock.parse_instant(expected_return_at):
        return False, visible_from, visible_until
    if now >= start - _QR_LEAD:
        return True, visible_from, visible_until
    return False, visible_from, visible_until


def outing_from_row(
    row: sqlite3.Row | dict[str, object], *, now: datetime | None = None, now_text: str | None = None
) -> OutingBody:
    current = now if now is not None else clock.utc_now()
    visible, visible_from, visible_until = qr_window(
        outing_type=row["type"],
        status=row["status"],
        starts_at=row["starts_at"],
        expected_return_at=row["expected_return_at"],
        exited_at=row["exited_at"],
        now=current,
    )
    return OutingBody(
        id=row["id"],
        permission_id=row["permission_id"],
        outing_type=row["type"],
        status=row["status"],
        place=row["place"],
        starts_at=row["starts_at"],
        qr_visible=visible,
        qr_visible_from=visible_from,
        qr_visible_until=visible_until,
        expected_return_at=row["expected_return_at"],
        grace_ends_at=row["grace_ends_at"],
        exited_at=row["exited_at"],
        exit_recorded_by_name=row["exit_recorded_by_name"],
        returned_at=row["returned_at"],
        return_recorded_by_name=row["return_recorded_by_name"],
        lateness=outing_lateness(row["status"], row["grace_ends_at"], now_text=now_text),
        created_at=row["created_at"],
    )


OUTING_SELECT = """
SELECT
  outings.id,
  outings.permission_id,
  outings.type,
  outings.status,
  outings.place,
  outings.starts_at,
  outings.expected_return_at,
  outings.grace_ends_at,
  outings.exited_at,
  outings.returned_at,
  outings.created_at,
  outings.hall_date,
  exit_staff.full_name AS exit_recorded_by_name,
  return_staff.full_name AS return_recorded_by_name
FROM outings
LEFT JOIN users AS exit_staff ON exit_staff.id = outings.exit_recorded_by
LEFT JOIN users AS return_staff ON return_staff.id = outings.return_recorded_by
"""


def load_open_outing_rows(
    connection: sqlite3.Connection, resident_id: str
) -> list[sqlite3.Row]:
    """Planned and outside outings for one resident, in one query.

    The home screen derives its ordinary window, its current outing, and
    its upcoming plans from these rows instead of reading them apart.
    """
    return connection.execute(
        OUTING_SELECT
        + """
        WHERE outings.resident_id = ?
          AND outings.status IN ('planned', 'outside')
        """,
        (resident_id,),
    ).fetchall()


def ordinary_window_is_open(
    connection: sqlite3.Connection,
    resident_id: str,
    now: datetime,
    *,
    except_outing_id: str | None = None,
    rows: list[sqlite3.Row] | None = None,
) -> bool:
    open_rows = rows if rows is not None else load_open_outing_rows(connection, resident_id)
    for row in open_rows:
        if row["type"] != "ordinary":
            continue
        if except_outing_id is not None and row["id"] == except_outing_id:
            continue
        visible, _, _ = qr_window(
            outing_type=row["type"],
            status=row["status"],
            starts_at=row["starts_at"],
            expected_return_at=row["expected_return_at"],
            exited_at=row["exited_at"],
            now=now,
            hall_date=row["hall_date"],
        )
        if visible:
            return True
    return False


def can_modify_outing(
    *,
    outing_type: str,
    status: str,
    starts_at: str | None,
    expected_return_at: str,
    exited_at: str | None,
    now: datetime,
) -> bool:
    """True only while she may still change or cancel this outing.

    False once its hall-pass window is open, and false while she is outside
    on it. Only a planned ordinary outing can be true.
    """
    if outing_type != "ordinary" or status != "planned":
        return False
    visible, _, _ = qr_window(
        outing_type=outing_type,
        status=status,
        starts_at=starts_at,
        expected_return_at=expected_return_at,
        exited_at=exited_at,
        now=now,
    )
    return not visible


def return_is_taken(
    connection: sqlite3.Connection,
    resident_id: str,
    expected_return_at: str,
    *,
    except_outing_id: str | None = None,
) -> bool:
    sql = """
        SELECT 1 FROM outings
        WHERE resident_id = ?
          AND expected_return_at = ?
          AND status IN ('planned', 'outside')
    """
    params: list[str] = [resident_id, expected_return_at]
    if except_outing_id is not None:
        sql += " AND id != ?"
        params.append(except_outing_id)
    row = connection.execute(sql, params).fetchone()
    return row is not None


def load_current_outing(
    connection: sqlite3.Connection,
    resident_id: str,
    moment: datetime,
    *,
    rows: list[sqlite3.Row] | None = None,
) -> OutingBody | None:
    """The outing she is outside on, or the soonest plan for today."""
    today = clock.hall_local_date(moment)
    open_rows = rows if rows is not None else load_open_outing_rows(connection, resident_id)
    current = [
        row
        for row in open_rows
        if row["status"] == "outside"
        or (row["status"] == "planned" and row["hall_date"] == today)
    ]
    current.sort(
        key=lambda row: (
            0 if row["status"] == "outside" else 1,
            row["expected_return_at"],
            row["id"],
        )
    )
    if not current:
        return None
    return outing_from_row(current[0])


def list_upcoming_page(
    connection: sqlite3.Connection,
    resident_id: str,
    *,
    limit: int,
    offset: int,
) -> tuple[int, list[OutingBody]]:
    """Upcoming planned/outside outings with COUNT + LIMIT/OFFSET in SQL."""
    rows = connection.execute(
        """
        WITH counted AS (
          SELECT COUNT(*) AS _total
          FROM outings
          WHERE resident_id = ? AND status IN ('planned', 'outside')
        ),
        paged AS (
          SELECT
            outings.id,
            outings.permission_id,
            outings.type,
            outings.status,
            outings.place,
            outings.starts_at,
            outings.expected_return_at,
            outings.grace_ends_at,
            outings.exited_at,
            outings.returned_at,
            outings.created_at,
            outings.hall_date,
            exit_staff.full_name AS exit_recorded_by_name,
            CAST(NULL AS TEXT) AS return_recorded_by_name
          FROM outings
          LEFT JOIN users AS exit_staff ON exit_staff.id = outings.exit_recorded_by
          WHERE outings.resident_id = ? AND outings.status IN ('planned', 'outside')
          ORDER BY outings.expected_return_at, outings.id
          LIMIT ? OFFSET ?
        )
        SELECT counted._total, paged.*
        FROM counted
        LEFT JOIN paged ON 1=1
        """,
        (resident_id, resident_id, limit, offset),
    ).fetchall()
    total = int(rows[0]["_total"]) if rows else 0
    now = clock.utc_now()
    now_text = clock.format_instant(now)
    return total, [
        outing_from_row(row, now=now, now_text=now_text)
        for row in rows
        if row["id"] is not None
    ]


def load_upcoming_outings(
    connection: sqlite3.Connection,
    resident_id: str,
    now: datetime,
    *,
    rows: list[sqlite3.Row] | None = None,
) -> list[UpcomingOuting]:
    """Planned ordinary outings whose expected return is still ahead.

    Soonest start first. Returned, cancelled, outside, and passed plans are
    left off. A plan inside its show window stays, with can_modify false.
    """
    now_text = clock.format_instant(now)
    open_rows = rows if rows is not None else load_open_outing_rows(connection, resident_id)
    planned = [
        row
        for row in open_rows
        if row["type"] == "ordinary"
        and row["status"] == "planned"
        and row["expected_return_at"] > now_text
    ]
    planned.sort(key=lambda row: (row["starts_at"] or row["expected_return_at"], row["id"]))
    return [
        UpcomingOuting(
            id=row["id"],
            place=row["place"],
            starts_at=row["starts_at"],
            expected_return_at=row["expected_return_at"],
            can_modify=can_modify_outing(
                outing_type=row["type"],
                status=row["status"],
                starts_at=row["starts_at"],
                expected_return_at=row["expected_return_at"],
                exited_at=row["exited_at"],
                now=now,
            ),
        )
        for row in planned
    ]


def load_outing(connection: sqlite3.Connection, outing_id: str) -> OutingBody:
    row = connection.execute(
        OUTING_SELECT + "WHERE outings.id = ?",
        (outing_id,),
    ).fetchone()
    if row is None:
        raise LookupError(outing_id)
    return outing_from_row(row)


def record_outing(
    connection: sqlite3.Connection,
    when: str,
    actor_user_id: str | None,
    action: str,
    outing_id: str,
    summary: str,
) -> None:
    record_audit(connection, when, actor_user_id, action, "outing", outing_id, summary)


def expire_passed_plans(connection: sqlite3.Connection, resident_id: str, now_text: str) -> int:
    rows = move_outings(
        connection,
        from_statuses=("planned",),
        to_status="cancelled",
        updated_at=now_text,
        resident_id=resident_id,
        before_column="expected_return_at",
        before_instant=now_text,
        fields={"cancelled_at": now_text},
    )
    record_audits(
        connection,
        [
            (
                now_text,
                None,
                "outing.cancelled",
                "outing",
                row["id"],
                f"A planned outing to {row['place']} was cancelled because the expected return passed.",
            )
            for row in rows
        ],
    )
    return len(rows)


def hours_refusal(moment: datetime, settings: sqlite3.Row) -> str | None:
    """None when the instant is inside that hall date's ordinary hours.

    The start and the end are both included. A later return needs a
    permission. An earlier return is outside ordinary hours.
    """
    local = moment.astimezone(clock.HALL_ZONE)
    month_day = local.strftime("%m-%d")
    summer_start = settings["summer_season_start"]
    winter_start = settings["winter_season_start"]
    if summer_start < winter_start:
        is_summer = summer_start <= month_day < winter_start
    else:
        is_summer = month_day >= summer_start or month_day < winter_start
    if is_summer:
        start = settings["summer_outing_start"]
        end = settings["summer_outing_end"]
    else:
        start = settings["winter_outing_start"]
        end = settings["winter_outing_end"]
    clock_time = local.strftime("%H:%M:%S")
    if clock_time < f"{start}:00":
        return "outside_ordinary_hours"
    if clock_time > f"{end}:00":
        return "permission_required"
    return None
