"""Register presence counts and resident rows for the warden desk."""

from __future__ import annotations

import sqlite3
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.residents.outings.records import (
    LATE_NOW_CLAUSE,
    LATE_PAST_CLAUSE,
    OUTING_SELECT,
    OutingBody,
    outing_from_row,
)
from app.shared import clock
from app.shared.like import like_contains
from app.shared.sms import academic_year_opening


RegisterState = Literal["inside", "outside", "late"]
RegisterFilter = Literal["inside", "outside", "late", "out"]
RegisterOrder = Literal["name", "back_by"]
GuardianNotice = Literal["not_due", "sent", "failed"]


class BlockRegisterCounts(BaseModel):
    model_config = ConfigDict(extra="forbid")
    block_id: str
    code: str
    name: str
    inside_count: int
    outside_count: int
    late_count: int
    pending_permission_count: int
    guests_in_hall_count: int
    guests_should_have_left_count: int
    pending_guest_stay_count: int


class RegisterSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")
    inside_count: int
    outside_count: int
    late_count: int
    pending_permission_count: int
    guests_in_hall_count: int
    guests_should_have_left_count: int
    pending_guest_stay_count: int
    blocks: list[BlockRegisterCounts]
    notifications_unread: bool = False
    notifications_unread_count: int = 0


class RegisterRow(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    full_name: str
    room_label: str
    presence: Literal["inside", "outside"]
    state: RegisterState
    block_name: str
    outing_type: Literal["ordinary", "late_night", "home_going"] | None = None
    outside_destination: str | None = None
    expected_return_at: str | None = None


class RegisterPage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    total: int
    limit: int
    offset: int
    items: list[RegisterRow]


class ResidentRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    full_name: str
    enrolment_number: str
    course: str | None = None
    room_label: str
    presence: Literal["inside", "outside"]
    state: RegisterState
    outing: OutingBody | None = None
    guardian_name: str
    guardian_notice: GuardianNotice


def _now_text() -> str:
    return clock.format_instant(clock.utc_now())


def register_state(presence: str, grace_ends_at: str | None, now_text: str) -> RegisterState:
    if presence != "outside":
        return "inside"
    if grace_ends_at is not None and now_text > grace_ends_at:
        return "late"
    return "outside"


_SUMMARY_SQL = """
SELECT
  blocks.id AS block_id,
  blocks.code,
  blocks.name,
  COALESCE(presence.inside_count, 0) AS inside_count,
  COALESCE(presence.outside_count, 0) AS outside_count,
  COALESCE(presence.late_count, 0) AS late_count,
  COALESCE(pending_permissions.pending_permission_count, 0) AS pending_permission_count,
  COALESCE(guests.guests_in_hall_count, 0) AS guests_in_hall_count,
  COALESCE(guests.guests_should_have_left_count, 0) AS guests_should_have_left_count,
  COALESCE(pending_stays.pending_guest_stay_count, 0) AS pending_guest_stay_count
FROM blocks
LEFT JOIN (
  SELECT
    rooms.block_id AS block_id,
    SUM(CASE WHEN residents.presence != 'outside' THEN 1 ELSE 0 END) AS inside_count,
    SUM(CASE WHEN residents.presence = 'outside'
             AND (open_outing.grace_ends_at IS NULL OR open_outing.grace_ends_at >= ?)
             THEN 1 ELSE 0 END) AS outside_count,
    SUM(CASE WHEN residents.presence = 'outside'
             AND open_outing.grace_ends_at IS NOT NULL
             AND open_outing.grace_ends_at < ?
             THEN 1 ELSE 0 END) AS late_count
  FROM residents
  JOIN users ON users.id = residents.user_id
  JOIN rooms ON rooms.id = residents.room_id
  LEFT JOIN outings AS open_outing
    ON open_outing.resident_id = residents.user_id
   AND open_outing.status = 'outside'
  WHERE (users.status = 'active' OR residents.presence = 'outside')
  GROUP BY rooms.block_id
) AS presence ON presence.block_id = blocks.id
LEFT JOIN (
  SELECT rooms.block_id AS block_id, COUNT(*) AS pending_permission_count
  FROM permissions
  JOIN residents ON residents.user_id = permissions.resident_id
  JOIN users ON users.id = residents.user_id
  JOIN rooms ON rooms.id = residents.room_id
  WHERE permissions.status = 'pending'
    AND users.status = 'active'
  GROUP BY rooms.block_id
) AS pending_permissions ON pending_permissions.block_id = blocks.id
LEFT JOIN (
  SELECT
    rooms.block_id AS block_id,
    COUNT(*) AS guests_in_hall_count,
    SUM(CASE WHEN guest_stays.guest_end_date < ? THEN 1 ELSE 0 END)
      AS guests_should_have_left_count
  FROM guest_stays
  JOIN residents ON residents.user_id = guest_stays.host_resident_id
  JOIN rooms ON rooms.id = residents.room_id
  WHERE guest_stays.status = 'approved'
    AND guest_stays.arrived_at IS NOT NULL
    AND guest_stays.departed_at IS NULL
  GROUP BY rooms.block_id
) AS guests ON guests.block_id = blocks.id
LEFT JOIN (
  SELECT rooms.block_id AS block_id, COUNT(*) AS pending_guest_stay_count
  FROM guest_stays
  JOIN residents ON residents.user_id = guest_stays.host_resident_id
  JOIN rooms ON rooms.id = residents.room_id
  WHERE guest_stays.status = 'pending'
    AND guest_stays.guest_identity_uploaded_at IS NOT NULL
  GROUP BY rooms.block_id
) AS pending_stays ON pending_stays.block_id = blocks.id
ORDER BY blocks.code COLLATE NOCASE, blocks.id
"""


def load_summary(connection: sqlite3.Connection) -> RegisterSummary:
    now_text = _now_text()
    today = clock.hall_local_date(clock.utc_now())
    rows = connection.execute(_SUMMARY_SQL, (now_text, now_text, today)).fetchall()
    block_counts = [
        BlockRegisterCounts(
            block_id=row["block_id"],
            code=row["code"],
            name=row["name"],
            inside_count=row["inside_count"],
            outside_count=row["outside_count"],
            late_count=row["late_count"],
            pending_permission_count=row["pending_permission_count"],
            guests_in_hall_count=row["guests_in_hall_count"],
            guests_should_have_left_count=row["guests_should_have_left_count"],
            pending_guest_stay_count=row["pending_guest_stay_count"],
        )
        for row in rows
    ]
    return RegisterSummary(
        inside_count=sum(block.inside_count for block in block_counts),
        outside_count=sum(block.outside_count for block in block_counts),
        late_count=sum(block.late_count for block in block_counts),
        pending_permission_count=sum(block.pending_permission_count for block in block_counts),
        guests_in_hall_count=sum(block.guests_in_hall_count for block in block_counts),
        guests_should_have_left_count=sum(
            block.guests_should_have_left_count for block in block_counts
        ),
        pending_guest_stay_count=sum(block.pending_guest_stay_count for block in block_counts),
        blocks=block_counts,
    )


def _row_from_resident(row: sqlite3.Row, now_text: str) -> RegisterRow:
    state = register_state(row["presence"], row["grace_ends_at"], now_text)
    inside = state == "inside"
    return RegisterRow(
        id=row["id"],
        full_name=row["full_name"],
        room_label=row["room_label"],
        presence=row["presence"],
        state=state,
        block_name=row["block_name"],
        outing_type=None if inside else row["outing_type"],
        outside_destination=None if inside else row["place"],
        expected_return_at=None if inside else row["expected_return_at"],
    )


_RESIDENT_SELECT = """
SELECT
  users.id,
  users.full_name,
  rooms.label AS room_label,
  blocks.name AS block_name,
  residents.presence,
  open_outing.type AS outing_type,
  open_outing.place,
  open_outing.expected_return_at,
  open_outing.grace_ends_at
FROM residents
JOIN users ON users.id = residents.user_id
JOIN rooms ON rooms.id = residents.room_id
JOIN blocks ON blocks.id = rooms.block_id
LEFT JOIN outings AS open_outing
  ON open_outing.resident_id = residents.user_id
 AND open_outing.status = 'outside'
WHERE (users.status = 'active' OR residents.presence = 'outside')
"""


def list_register(
    connection: sqlite3.Connection,
    *,
    q: str | None,
    state: RegisterFilter | None,
    block_id: str | None,
    limit: int,
    offset: int,
    order: RegisterOrder = "name",
) -> RegisterPage:
    now_text = _now_text()
    params: list[object] = []
    filters: list[str] = []
    if q:
        filters.append(
            "(lower(users.full_name) LIKE ? ESCAPE '\\'"
            " OR lower(rooms.label) LIKE ? ESCAPE '\\')"
        )
        pattern = like_contains(q.strip().lower())
        params.extend([pattern, pattern])
    if block_id:
        filters.append("rooms.block_id = ?")
        params.append(block_id)
    if state == "inside":
        filters.append("residents.presence != 'outside'")
    elif state == "outside":
        filters.append("residents.presence = 'outside'")
        filters.append("(open_outing.grace_ends_at IS NULL OR open_outing.grace_ends_at >= ?)")
        params.append(now_text)
    elif state == "out":
        filters.append("residents.presence = 'outside'")
    elif state == "late":
        filters.append("residents.presence = 'outside'")
        filters.append("open_outing.grace_ends_at IS NOT NULL")
        filters.append("open_outing.grace_ends_at < ?")
        params.append(now_text)
    where_extra = (" AND " + " AND ".join(filters)) if filters else ""
    joins = [
        "JOIN users ON users.id = residents.user_id",
        "JOIN rooms ON rooms.id = residents.room_id",
    ]
    needs_outing_in_where = state in ("outside", "late")
    if needs_outing_in_where:
        joins.append(
            "LEFT JOIN outings AS open_outing\n"
            "  ON open_outing.resident_id = residents.user_id\n"
            " AND open_outing.status = 'outside'"
        )
    count_joins = [
        "JOIN users ON users.id = residents.user_id",
    ]
    if q or block_id:
        count_joins.append("JOIN rooms ON rooms.id = residents.room_id")
    if needs_outing_in_where:
        count_joins.append(
            "LEFT JOIN outings AS open_outing\n"
            "  ON open_outing.resident_id = residents.user_id\n"
            " AND open_outing.status = 'outside'"
        )
    back_by = (
        "open_outing.expected_return_at IS NULL, open_outing.expected_return_at, "
        if order == "back_by"
        else ""
    )
    rows = connection.execute(
        f"""
        WITH counted AS (
          SELECT COUNT(*) AS _total
          FROM residents
          {' '.join(count_joins)}
          WHERE (users.status = 'active' OR residents.presence = 'outside'){where_extra}
        ),
        paged AS (
          SELECT
            users.id,
            users.full_name,
            rooms.label AS room_label,
            blocks.name AS block_name,
            residents.presence,
            open_outing.type AS outing_type,
            open_outing.place,
            open_outing.expected_return_at,
            open_outing.grace_ends_at
          FROM residents
          JOIN users ON users.id = residents.user_id
          JOIN rooms ON rooms.id = residents.room_id
          JOIN blocks ON blocks.id = rooms.block_id
          LEFT JOIN outings AS open_outing
            ON open_outing.resident_id = residents.user_id
           AND open_outing.status = 'outside'
          WHERE (users.status = 'active' OR residents.presence = 'outside'){where_extra}
          ORDER BY {back_by}users.full_name COLLATE NOCASE, users.id
          LIMIT ? OFFSET ?
        )
        SELECT counted._total, paged.*
        FROM counted
        LEFT JOIN paged ON 1=1
        """,
        [*params, *params, limit, offset],
    ).fetchall()
    total = int(rows[0]["_total"]) if rows else 0
    items = [
        _row_from_resident(row, now_text)
        for row in rows
        if row["id"] is not None
    ]
    return RegisterPage(total=total, limit=limit, offset=offset, items=items)


def load_open_outing(
    connection: sqlite3.Connection, resident_id: str
) -> OutingBody | None:
    row = connection.execute(
        OUTING_SELECT
        + """
        WHERE outings.resident_id = ?
          AND outings.status = 'outside'
        LIMIT 1
        """,
        (resident_id,),
    ).fetchone()
    if row is None:
        return None
    return outing_from_row(row)


def guardian_notice_for(
    connection: sqlite3.Connection,
    *,
    outing: OutingBody | None,
    state: RegisterState,
    resident_id: str,
    now_text: str | None = None,
    late_status: str | None = None,
    late_checked: bool = False,
    academic_year_start: str | None = None,
) -> GuardianNotice:
    if outing is None or state != "late":
        return "not_due"
    if not late_checked:
        row = connection.execute(
            """
            SELECT status
            FROM guardian_messages
            WHERE dedupe_key = 'late:' || ?
            LIMIT 1
            """,
            (outing.id,),
        ).fetchone()
        late_status = None if row is None else row["status"]
    if late_status == "sent":
        return "sent"
    # The third-late message is per resident per year and carries no outing,
    # so a late that is the third this year is also a told guardian.
    if academic_year_start is None:
        academic_year_start = connection.execute(
            "SELECT academic_year_start FROM hall_settings WHERE id = 'hall'"
        ).fetchone()["academic_year_start"]
    opening = academic_year_opening(
        clock.hall_calendar_date(now_text or _now_text()), academic_year_start
    )
    third = connection.execute(
        """
        SELECT status
        FROM guardian_messages
        WHERE resident_id = ? AND notice_type = 'third_late' AND year_key = ?
        ORDER BY created_at DESC, id DESC
        LIMIT 1
        """,
        (resident_id, opening.isoformat()),
    ).fetchone()
    if third is not None and third["status"] == "sent":
        return "sent"
    if late_status is not None or third is not None:
        return "failed"
    return "not_due"


def load_resident_record(connection: sqlite3.Connection, resident_id: str) -> ResidentRecord | None:
    now_text = _now_text()
    row = connection.execute(
        """
        SELECT
          users.id,
          users.full_name,
          residents.enrolment_number,
          residents.course,
          rooms.label AS room_label,
          residents.presence,
          residents.guardian_name,
          hall_settings.academic_year_start,
          open_outing.id AS outing_id,
          open_outing.permission_id AS outing_permission_id,
          open_outing.type AS outing_type,
          open_outing.status AS outing_status,
          open_outing.place AS outing_place,
          open_outing.starts_at AS outing_starts_at,
          open_outing.expected_return_at AS outing_expected_return_at,
          open_outing.grace_ends_at AS outing_grace_ends_at,
          open_outing.exited_at AS outing_exited_at,
          open_outing.returned_at AS outing_returned_at,
          open_outing.created_at AS outing_created_at,
          open_outing.hall_date AS outing_hall_date,
          exit_staff.full_name AS outing_exit_recorded_by_name,
          late_msg.status AS late_notice_status
        FROM residents
        JOIN users ON users.id = residents.user_id
        JOIN rooms ON rooms.id = residents.room_id
        CROSS JOIN hall_settings
        LEFT JOIN outings AS open_outing
          ON open_outing.resident_id = residents.user_id
         AND open_outing.status = 'outside'
        LEFT JOIN users AS exit_staff
          ON exit_staff.id = open_outing.exit_recorded_by
        LEFT JOIN guardian_messages AS late_msg
          ON late_msg.dedupe_key = 'late:' || open_outing.id
        WHERE residents.user_id = ?
          AND hall_settings.id = 'hall'
        """,
        (resident_id,),
    ).fetchone()
    if row is None:
        return None
    state = register_state(row["presence"], row["outing_grace_ends_at"], now_text)
    if row["outing_id"] is None:
        outing = None
    else:
        outing = outing_from_row(
            {
                "id": row["outing_id"],
                "permission_id": row["outing_permission_id"],
                "type": row["outing_type"],
                "status": row["outing_status"],
                "place": row["outing_place"],
                "starts_at": row["outing_starts_at"],
                "expected_return_at": row["outing_expected_return_at"],
                "grace_ends_at": row["outing_grace_ends_at"],
                "exited_at": row["outing_exited_at"],
                "returned_at": row["outing_returned_at"],
                "created_at": row["outing_created_at"],
                "hall_date": row["outing_hall_date"],
                "exit_recorded_by_name": row["outing_exit_recorded_by_name"],
                "return_recorded_by_name": None,
            },
            now_text=now_text,
        )
    return ResidentRecord(
        id=row["id"],
        full_name=row["full_name"],
        enrolment_number=row["enrolment_number"],
        course=row["course"],
        room_label=row["room_label"],
        presence=row["presence"],
        state=state,
        outing=outing,
        guardian_name=row["guardian_name"],
        guardian_notice=guardian_notice_for(
            connection,
            outing=outing,
            state=state,
            resident_id=resident_id,
            now_text=now_text,
            late_status=row["late_notice_status"],
            late_checked=True,
            academic_year_start=row["academic_year_start"],
        ),
    )


LateSource = Literal["ordinary", "late_night", "home_going"]
LateState = Literal["now", "past"]


class LateReturnRow(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    resident_id: str
    resident_name: str
    room_label: str
    block_id: str
    block_name: str
    source: LateSource
    due_at: str
    returned_at: str | None
    minutes_late: int


class LateReturnPage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    total: int
    limit: int
    offset: int
    items: list[LateReturnRow]


def _minutes_between(earlier: str, later: str) -> int:
    seconds = (clock.parse_instant(later) - clock.parse_instant(earlier)).total_seconds()
    return int(seconds // 60)


def list_late_returns(
    connection: sqlite3.Connection,
    *,
    source: LateSource | None,
    state: LateState | None,
    first_day: str | None,
    last_day: str | None,
    limit: int,
    offset: int,
) -> LateReturnPage:
    """Outings past grace: still outside (now) or returned after grace (past)."""
    now_text = _now_text()
    params: list[object] = []
    if state == "now":
        filters = [LATE_NOW_CLAUSE]
        params.append(now_text)
    elif state == "past":
        filters = [LATE_PAST_CLAUSE]
    else:
        filters = []
    common_filters: list[str] = []
    if source is not None:
        common_filters.append("outings.type = ?")
        params.append(source)
    if first_day is not None:
        common_filters.append("outings.hall_date >= ?")
        params.append(first_day)
    if last_day is not None:
        common_filters.append("outings.hall_date <= ?")
        params.append(last_day)
    if state is not None:
        all_filters = [*filters, *common_filters]
        from_where = f"""
            FROM outings
            CROSS JOIN users ON users.id = outings.resident_id
            CROSS JOIN residents ON residents.user_id = outings.resident_id
            CROSS JOIN rooms ON rooms.id = residents.room_id
            CROSS JOIN blocks ON blocks.id = rooms.block_id
            WHERE {' AND '.join(all_filters)}
        """
        total = connection.execute(
            f"SELECT COUNT(*) AS n FROM outings WHERE {' AND '.join(all_filters)}",
            params,
        ).fetchone()["n"]
        rows = connection.execute(
            f"""
            SELECT
              outings.id,
              outings.resident_id,
              users.full_name AS resident_name,
              rooms.label AS room_label,
              blocks.id AS block_id,
              blocks.name AS block_name,
              outings.type AS source,
              outings.expected_return_at AS due_at,
              outings.returned_at
            {from_where}
            ORDER BY outings.expected_return_at DESC, outings.id DESC
            LIMIT ? OFFSET ?
            """,
            [*params, limit, offset],
        ).fetchall()
    else:
        now_filters = [LATE_NOW_CLAUSE, *common_filters]
        past_filters = [LATE_PAST_CLAUSE, *common_filters]
        now_where = " AND ".join(now_filters)
        past_where = " AND ".join(past_filters)
        now_params = [now_text, *params]
        past_params = [*params]
        total = connection.execute(
            f"""
            SELECT
              (SELECT COUNT(*) FROM outings WHERE {now_where})
              + (SELECT COUNT(*) FROM outings WHERE {past_where}) AS n
            """,
            [*now_params, *past_params],
        ).fetchone()["n"]
        rows = connection.execute(
            f"""
            SELECT
              late.id,
              late.resident_id,
              users.full_name AS resident_name,
              rooms.label AS room_label,
              blocks.id AS block_id,
              blocks.name AS block_name,
              late.type AS source,
              late.expected_return_at AS due_at,
              late.returned_at
            FROM (
              SELECT outings.id, outings.resident_id, outings.type, outings.expected_return_at, outings.returned_at
              FROM outings
              WHERE {now_where}
              UNION ALL
              SELECT outings.id, outings.resident_id, outings.type, outings.expected_return_at, outings.returned_at
              FROM outings
              WHERE {past_where}
            ) AS late
            JOIN users ON users.id = late.resident_id
            JOIN residents ON residents.user_id = late.resident_id
            JOIN rooms ON rooms.id = residents.room_id
            JOIN blocks ON blocks.id = rooms.block_id
            ORDER BY late.expected_return_at DESC, late.id DESC
            LIMIT ? OFFSET ?
            """,
            [*now_params, *past_params, limit, offset],
        ).fetchall()
    items = [
        LateReturnRow(
            id=row["id"],
            resident_id=row["resident_id"],
            resident_name=row["resident_name"],
            room_label=row["room_label"],
            block_id=row["block_id"],
            block_name=row["block_name"],
            source=row["source"],
            due_at=row["due_at"],
            returned_at=row["returned_at"],
            minutes_late=_minutes_between(row["due_at"], row["returned_at"] or now_text),
        )
        for row in rows
    ]
    return LateReturnPage(total=total, limit=limit, offset=offset, items=items)


# Staff inbox events. Nothing writes a notification row: an event is a
# permission or guest stay being requested (created_at) or an outing passing
# grace (grace_ends_at), read from those records with its outcome so far.
# Per caller, an event is read when it is at or before her mark-all instant
# (staff.notifications_read_at, or her account creation before the first
# mark-all) or has a row in staff_notification_reads.
EVENTS_SQL = """
SELECT events.id, events.kind, events.record_id, events.resident_id, events.occurred_at,
       events.needs_action, events.outcome, events.decided_at,
       users.full_name AS resident_name, rooms.label AS room_label,
       blocks.id AS block_id, blocks.name AS block_name,
       decider.full_name AS decided_by_name
FROM (
  SELECT 'permission_requested:' || id AS id, 'permission_requested' AS kind,
         id AS record_id, resident_id, created_at AS occurred_at,
         status = 'pending' AS needs_action,
         CASE status WHEN 'pending' THEN NULL WHEN 'rejected' THEN 'declined'
           WHEN 'cancelled' THEN 'cancelled' ELSE 'approved' END AS outcome,
         CASE status WHEN 'pending' THEN NULL WHEN 'cancelled' THEN updated_at
           ELSE decided_at END AS decided_at,
         CASE status WHEN 'cancelled' THEN resident_id ELSE decided_by END AS decider_id
  FROM permissions
  UNION ALL
  SELECT 'guest_stay_requested:' || id, 'guest_stay_requested', id, host_resident_id,
         created_at, status = 'pending',
         CASE status WHEN 'pending' THEN NULL WHEN 'rejected' THEN 'declined'
           WHEN 'cancelled' THEN 'cancelled' ELSE 'approved' END,
         CASE status WHEN 'pending' THEN NULL WHEN 'cancelled' THEN updated_at
           ELSE decided_at END,
         CASE status WHEN 'cancelled' THEN host_resident_id ELSE decided_by END
  FROM guest_stays
  WHERE guest_identity_uploaded_at IS NOT NULL
  UNION ALL
  SELECT 'resident_late:' || id, 'resident_late', id, resident_id, grace_ends_at,
         status = 'outside',
         CASE status WHEN 'returned' THEN 'returned' END,
         returned_at, return_recorded_by
  FROM outings
  WHERE grace_ends_at < :now
    AND (status = 'outside' OR (status = 'returned' AND returned_at > grace_ends_at))
) AS events
JOIN users ON users.id = events.resident_id
JOIN residents ON residents.user_id = events.resident_id
JOIN rooms ON rooms.id = residents.room_id
JOIN blocks ON blocks.id = rooms.block_id
LEFT JOIN users AS decider ON decider.id = events.decider_id
"""

# The caller's view of EVENTS_SQL: adds read_at. Needs :now, :user_id, :mark.
READ_EVENTS_SQL = f"""
SELECT read_events.*,
       CASE
         WHEN reads.read_at IS NOT NULL THEN reads.read_at
         WHEN read_events.occurred_at <= :mark THEN :mark
       END AS read_at
FROM ({EVENTS_SQL}) AS read_events
LEFT JOIN staff_notification_reads AS reads
  ON reads.user_id = :user_id AND reads.notification_id = read_events.id
"""


def notifications_read_at(connection: sqlite3.Connection, user_id: str) -> str:
    """Her mark-all instant. Before her first mark-all, her account creation."""
    row = connection.execute(
        """
        SELECT COALESCE(staff.notifications_read_at, users.created_at)
        FROM users LEFT JOIN staff ON staff.user_id = users.id
        WHERE users.id = ?
        """,
        (user_id,),
    ).fetchone()
    return "" if row is None or row[0] is None else row[0]


def _read_params(connection: sqlite3.Connection, user_id: str, now_text: str) -> dict:
    return {"now": now_text, "user_id": user_id, "mark": notifications_read_at(connection, user_id)}


def unread_count(
    connection: sqlite3.Connection,
    user_id: str,
    now_text: str | None = None,
    *,
    up_to: str | None = None,
    mark: str | None = None,
) -> int:
    now = now_text or _now_text()
    limit_at = up_to or now
    params: dict[str, object] = {"user_id": user_id, "now": now, "up_to": limit_at}
    if mark is not None:
        mark_cte = ""
        mark_expr = ":mark"
        params["mark"] = mark
    else:
        mark_cte = """
        WITH m AS (
          SELECT COALESCE(
            (SELECT COALESCE(staff.notifications_read_at, users.created_at)
             FROM users LEFT JOIN staff ON staff.user_id = users.id
             WHERE users.id = :user_id),
            ''
          ) AS mark
        )
        """
        mark_expr = "(SELECT mark FROM m)"
    return connection.execute(
        f"""
        {mark_cte}
        SELECT
          (
            SELECT COUNT(*)
            FROM permissions
            WHERE permissions.created_at > {mark_expr}
              AND permissions.created_at <= :up_to
              AND NOT EXISTS (
                SELECT 1 FROM staff_notification_reads AS reads
                WHERE reads.user_id = :user_id
                  AND reads.notification_id = 'permission_requested:' || permissions.id
              )
          )
          + (
            SELECT COUNT(*)
            FROM guest_stays
            WHERE guest_stays.guest_identity_uploaded_at IS NOT NULL
              AND guest_stays.created_at > {mark_expr}
              AND guest_stays.created_at <= :up_to
              AND NOT EXISTS (
                SELECT 1 FROM staff_notification_reads AS reads
                WHERE reads.user_id = :user_id
                  AND reads.notification_id = 'guest_stay_requested:' || guest_stays.id
              )
          )
          + (
            SELECT COUNT(*)
            FROM outings
            WHERE outings.status = 'outside'
              AND outings.grace_ends_at > {mark_expr}
              AND outings.grace_ends_at < :now
              AND outings.grace_ends_at <= :up_to
              AND NOT EXISTS (
                SELECT 1 FROM staff_notification_reads AS reads
                WHERE reads.user_id = :user_id
                  AND reads.notification_id = 'resident_late:' || outings.id
              )
          )
          + (
            SELECT COUNT(*)
            FROM outings
            WHERE outings.status = 'returned'
              AND outings.returned_at > outings.grace_ends_at
              AND outings.grace_ends_at > {mark_expr}
              AND outings.grace_ends_at < :now
              AND outings.grace_ends_at <= :up_to
              AND NOT EXISTS (
                SELECT 1 FROM staff_notification_reads AS reads
                WHERE reads.user_id = :user_id
                  AND reads.notification_id = 'resident_late:' || outings.id
              )
          )
        """,
        params,
    ).fetchone()[0]


def list_events(
    connection: sqlite3.Connection,
    user_id: str,
    *,
    now_text: str,
    since: str,
    filters: list[str],
    extra: dict,
    limit: int,
    mark: str | None = None,
    inbox_filter: str = "all",
    has_search_or_block: bool = False,
) -> list[sqlite3.Row]:
    resolved_mark = mark if mark is not None else notifications_read_at(connection, user_id)
    params: dict[str, object] = {
        "now": now_text,
        "user_id": user_id,
        "mark": resolved_mark,
        **extra,
        "since": since,
        "limit": limit,
    }
    perm_where = ["permissions.created_at >= :since"]
    stay_where = [
        "guest_stays.guest_identity_uploaded_at IS NOT NULL",
        "guest_stays.created_at >= :since",
    ]
    out_now_where = [
        "outings.status = 'outside'",
        "outings.grace_ends_at < :now",
        "outings.grace_ends_at >= :since",
    ]
    out_past_where = [
        "outings.status = 'returned'",
        "outings.returned_at > outings.grace_ends_at",
        "outings.grace_ends_at < :now",
        "outings.grace_ends_at >= :since",
    ]
    if "from_at" in extra:
        perm_where.append("permissions.created_at >= :from_at")
        stay_where.append("guest_stays.created_at >= :from_at")
        out_now_where.append("outings.grace_ends_at >= :from_at")
        out_past_where.append("outings.grace_ends_at >= :from_at")
    if "to_at" in extra:
        perm_where.append("permissions.created_at <= :to_at")
        stay_where.append("guest_stays.created_at <= :to_at")
        out_now_where.append("outings.grace_ends_at <= :to_at")
        out_past_where.append("outings.grace_ends_at <= :to_at")
    if "c_at" in extra:
        perm_where.append(
            "(permissions.created_at < :c_at OR (permissions.created_at = :c_at AND ('permission_requested:' || permissions.id) < :c_id))"
        )
        stay_where.append(
            "(guest_stays.created_at < :c_at OR (guest_stays.created_at = :c_at AND ('guest_stay_requested:' || guest_stays.id) < :c_id))"
        )
        out_now_where.append(
            "(outings.grace_ends_at < :c_at OR (outings.grace_ends_at = :c_at AND ('resident_late:' || outings.id) < :c_id))"
        )
        out_past_where.append(
            "(outings.grace_ends_at < :c_at OR (outings.grace_ends_at = :c_at AND ('resident_late:' || outings.id) < :c_id))"
        )
    if inbox_filter == "unread":
        perm_where.extend(
            [
                "permissions.created_at > :mark",
                "NOT EXISTS (SELECT 1 FROM staff_notification_reads r WHERE r.user_id = :user_id AND r.notification_id = 'permission_requested:' || permissions.id)",
            ]
        )
        stay_where.extend(
            [
                "guest_stays.created_at > :mark",
                "NOT EXISTS (SELECT 1 FROM staff_notification_reads r WHERE r.user_id = :user_id AND r.notification_id = 'guest_stay_requested:' || guest_stays.id)",
            ]
        )
        out_now_where.extend(
            [
                "outings.grace_ends_at > :mark",
                "NOT EXISTS (SELECT 1 FROM staff_notification_reads r WHERE r.user_id = :user_id AND r.notification_id = 'resident_late:' || outings.id)",
            ]
        )
        out_past_where.extend(
            [
                "outings.grace_ends_at > :mark",
                "NOT EXISTS (SELECT 1 FROM staff_notification_reads r WHERE r.user_id = :user_id AND r.notification_id = 'resident_late:' || outings.id)",
            ]
        )
    elif inbox_filter == "needs_action":
        perm_where.append("permissions.status = 'pending'")
        stay_where.append("guest_stays.status = 'pending'")

    res_filter_joins = ""
    res_filter_preds: list[str] = []
    if "block_id" in extra:
        res_filter_joins = (
            "JOIN residents AS rf_res ON rf_res.user_id = {rid} "
            "JOIN rooms AS rf_room ON rf_room.id = rf_res.room_id"
        )
        res_filter_preds.append("rf_room.block_id = :block_id")
    if "q" in extra:
        if not res_filter_joins:
            res_filter_joins = (
                "JOIN residents AS rf_res ON rf_res.user_id = {rid} "
                "JOIN rooms AS rf_room ON rf_room.id = rf_res.room_id"
            )
        res_filter_joins += " JOIN users AS rf_user ON rf_user.id = {rid}"
        res_filter_preds.append(
            "(lower(rf_user.full_name) LIKE :q ESCAPE '\\' OR lower(rf_room.label) LIKE :q ESCAPE '\\')"
        )
    if res_filter_preds:
        res_pred_sql = " AND " + " AND ".join(res_filter_preds)
    else:
        res_pred_sql = ""

    def _branch(select_sql: str, where_list: list[str], rid_col: str, order_col: str, id_col: str) -> str:
        joins = res_filter_joins.format(rid=rid_col) if res_filter_joins else ""
        return f"""
        SELECT * FROM (
          {select_sql}
          {joins}
          WHERE {' AND '.join(where_list)}{res_pred_sql}
          ORDER BY {order_col} DESC, {id_col} DESC
          LIMIT :limit
        )
        """

    branches = [
        _branch(
            """
            SELECT 'permission_requested:' || permissions.id AS id,
                   'permission_requested' AS kind,
                   permissions.id AS record_id,
                   permissions.resident_id,
                   permissions.created_at AS occurred_at,
                   permissions.status = 'pending' AS needs_action,
                   CASE permissions.status WHEN 'pending' THEN NULL WHEN 'rejected' THEN 'declined'
                     WHEN 'cancelled' THEN 'cancelled' ELSE 'approved' END AS outcome,
                   CASE permissions.status WHEN 'pending' THEN NULL WHEN 'cancelled' THEN permissions.updated_at
                     ELSE permissions.decided_at END AS decided_at,
                   CASE permissions.status WHEN 'cancelled' THEN permissions.resident_id
                     ELSE permissions.decided_by END AS decider_id
            FROM permissions
            """,
            perm_where,
            "permissions.resident_id",
            "permissions.created_at",
            "permissions.id",
        ),
        _branch(
            """
            SELECT 'guest_stay_requested:' || guest_stays.id AS id,
                   'guest_stay_requested' AS kind,
                   guest_stays.id AS record_id,
                   guest_stays.host_resident_id AS resident_id,
                   guest_stays.created_at AS occurred_at,
                   guest_stays.status = 'pending' AS needs_action,
                   CASE guest_stays.status WHEN 'pending' THEN NULL WHEN 'rejected' THEN 'declined'
                     WHEN 'cancelled' THEN 'cancelled' ELSE 'approved' END AS outcome,
                   CASE guest_stays.status WHEN 'pending' THEN NULL WHEN 'cancelled' THEN guest_stays.updated_at
                     ELSE guest_stays.decided_at END AS decided_at,
                   CASE guest_stays.status WHEN 'cancelled' THEN guest_stays.host_resident_id
                     ELSE guest_stays.decided_by END AS decider_id
            FROM guest_stays
            """,
            stay_where,
            "guest_stays.host_resident_id",
            "guest_stays.created_at",
            "guest_stays.id",
        ),
        _branch(
            """
            SELECT 'resident_late:' || outings.id AS id,
                   'resident_late' AS kind,
                   outings.id AS record_id,
                   outings.resident_id,
                   outings.grace_ends_at AS occurred_at,
                   1 AS needs_action,
                   NULL AS outcome,
                   outings.returned_at AS decided_at,
                   outings.return_recorded_by AS decider_id
            FROM outings
            """,
            out_now_where,
            "outings.resident_id",
            "outings.grace_ends_at",
            "outings.id",
        ),
    ]
    if inbox_filter != "needs_action":
        branches.append(
            _branch(
                """
                SELECT 'resident_late:' || outings.id AS id,
                       'resident_late' AS kind,
                       outings.id AS record_id,
                       outings.resident_id,
                       outings.grace_ends_at AS occurred_at,
                       0 AS needs_action,
                       'returned' AS outcome,
                       outings.returned_at AS decided_at,
                       outings.return_recorded_by AS decider_id
                FROM outings
                """,
                out_past_where,
                "outings.resident_id",
                "outings.grace_ends_at",
                "outings.id",
            )
        )
    union_sql = " UNION ALL ".join(branches)
    return connection.execute(
        f"""
        SELECT top.*,
               users.full_name AS resident_name,
               rooms.label AS room_label,
               blocks.name AS block_name,
               decider.full_name AS decided_by_name,
               CASE
                 WHEN reads.read_at IS NOT NULL THEN reads.read_at
                 WHEN top.occurred_at <= :mark THEN :mark
               END AS read_at
        FROM (
          SELECT * FROM ({union_sql})
          ORDER BY occurred_at DESC, id DESC
          LIMIT :limit
        ) AS top
        JOIN users ON users.id = top.resident_id
        JOIN residents ON residents.user_id = top.resident_id
        JOIN rooms ON rooms.id = residents.room_id
        JOIN blocks ON blocks.id = rooms.block_id
        LEFT JOIN users AS decider ON decider.id = top.decider_id
        LEFT JOIN staff_notification_reads AS reads
          ON reads.user_id = :user_id AND reads.notification_id = top.id
        ORDER BY top.occurred_at DESC, top.id DESC
        """,
        params,
    ).fetchall()


_EVENT_TABLES = {
    "permission_requested": "SELECT 1 FROM permissions WHERE id = ?",
    "guest_stay_requested": "SELECT 1 FROM guest_stays WHERE id = ?",
    "resident_late": """
        SELECT 1 FROM outings WHERE id = ? AND grace_ends_at < ?
          AND (status = 'outside' OR (status = 'returned' AND returned_at > grace_ends_at))
    """,
}


def event_exists(connection: sqlite3.Connection, notification_id: str, now_text: str) -> bool:
    kind, _, record_id = notification_id.partition(":")
    sql = _EVENT_TABLES.get(kind)
    if sql is None or not record_id:
        return False
    params = (record_id, now_text) if kind == "resident_late" else (record_id,)
    return connection.execute(sql, params).fetchone() is not None
