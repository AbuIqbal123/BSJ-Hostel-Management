"""Guardian and office SMS. Development uses the mock driver only.

dedupe_key text is fixed by the CHECK on guardian_messages (migration 0029).
A second insert of the same key does nothing, except a guest digest may
replace a failed row for that phone and hall date.
"""

from __future__ import annotations

import sqlite3
import uuid
from datetime import date, datetime

from app.residents.outings.records import LATE_OUTING_CLAUSE
from app.shared import clock
from app.shared.audit import record_audit, record_audits
from app.shared.config import get_settings

SMS_BODY_LIMIT = 480
_LATE_THRESHOLD = 3

_AUDIT = {
    "late_notice": "sms.late_notice",
    "return_notice": "sms.return_notice",
    "third_late": "sms.third_late",
    "permission_approved": "sms.permission_approved",
    "guest_digest": "sms.guest_digest",
}

_PERMISSION_LABEL = {
    "late_night": "late night",
    "home_going": "home going",
}


def format_local_stamp(instant_utc: str) -> str:
    local = clock.parse_instant(instant_utc).astimezone(clock.HALL_ZONE)
    return f"{local.day} {local.strftime('%B %Y')}, {clock.hall_time_12(instant_utc)}"


def format_hall_day(day: date) -> str:
    return f"{day.day} {day.strftime('%B %Y')}"


def fill_template(template: str, values: dict[str, str]) -> str:
    body = template
    for key, value in values.items():
        body = body.replace("{" + key + "}", value)
    return body


def academic_year_opening(hall_day: date, month_day: str) -> date:
    """Hall date the current academic year opened. month_day is MM-DD."""
    month = int(month_day[:2])
    day = int(month_day[3:5])
    opening = date(hall_day.year, month, day)
    if hall_day >= opening:
        return opening
    return date(hall_day.year - 1, month, day)


def hall_date_start_utc(day: date) -> str:
    local = datetime(day.year, day.month, day.day, tzinfo=clock.HALL_ZONE)
    return clock.format_instant(local)


def compose_digest_body(
    template: str, values: dict[str, str], lines: list[str]
) -> tuple[str, bool]:
    """Fill the digest. Drop trailing lines until the body fits, then say how many remain."""

    def filled(shown: list[str], hidden: int) -> str:
        listing = "\n".join(shown)
        if hidden:
            suffix = f"+{hidden} more in app"
            listing = f"{listing}\n{suffix}" if listing else suffix
        return fill_template(
            template,
            {**values, "lines": listing, "count": str(len(lines))},
        )

    full = filled(lines, 0)
    if len(full) <= SMS_BODY_LIMIT:
        return full, False
    for keep in range(len(lines) - 1, -1, -1):
        body = filled(lines[:keep], len(lines) - keep)
        if len(body) <= SMS_BODY_LIMIT:
            return body, True
    suffix = f"+{len(lines)} more in app"
    body = filled([], len(lines))
    if len(body) <= SMS_BODY_LIMIT:
        return body, True
    if len(suffix) >= SMS_BODY_LIMIT:
        return suffix[:SMS_BODY_LIMIT], True
    trimmed = body[: SMS_BODY_LIMIT - len(suffix) - 1].rstrip()
    return f"{trimmed} {suffix}", True


def _mock_send(body: str) -> tuple[str, str | None, str | None]:
    """Record-only send. Never contacts a phone network."""
    _ = body
    return "sent", f"mock-{uuid.uuid4().hex[:12]}", None


def _insert_message(
    connection: sqlite3.Connection,
    *,
    outing_id: str | None,
    resident_id: str | None,
    permission_id: str | None,
    year_key: str | None,
    digest_hall_date: str | None,
    notice_type: str,
    phone: str,
    body: str,
    now_text: str,
    summary: str,
    actor_user_id: str | None = None,
) -> bool:
    settings = get_settings()
    driver = settings.sms_driver
    if driver == "mock":
        status, reference, error = _mock_send(body)
    else:
        # Live provider stays a stub until the hall configures DLT.
        status, reference, error = "failed", None, "Live SMS driver is not configured in this build."
    if notice_type == "late_notice":
        dedupe_key = f"late:{outing_id}"
    elif notice_type == "return_notice":
        dedupe_key = f"return:{outing_id}"
    elif notice_type == "third_late":
        dedupe_key = f"third_late:{resident_id}:{year_key}"
    elif notice_type == "permission_approved":
        dedupe_key = f"permission:{permission_id}"
    else:
        dedupe_key = f"digest:{digest_hall_date}:{phone}"
    message_id = str(uuid.uuid4())
    # Digests may retry a failed send for the same phone and hall date.
    # Other notice types stay insert-once.
    if notice_type == "guest_digest":
        conflict = """
        ON CONFLICT (dedupe_key) DO UPDATE SET
          body = excluded.body,
          driver = excluded.driver,
          status = excluded.status,
          provider_reference = excluded.provider_reference,
          error = excluded.error,
          created_at = excluded.created_at
        WHERE guardian_messages.status = 'failed'
        """
    else:
        conflict = "ON CONFLICT (dedupe_key) DO NOTHING"
    cursor = connection.execute(
        f"""
        INSERT INTO guardian_messages (
          id, outing_id, resident_id, permission_id, year_key, digest_hall_date,
          notice_type, dedupe_key, recipient_phone, body,
          driver, status, provider_reference, error, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        {conflict}
        RETURNING id
        """,
        (
            message_id,
            outing_id,
            resident_id,
            permission_id,
            year_key,
            digest_hall_date,
            notice_type,
            dedupe_key,
            phone,
            body,
            driver,
            status,
            reference,
            error,
            now_text,
        ),
    )
    # The id after the write. A digest retry keeps the original row.
    stored = cursor.fetchone()
    if stored is None:
        return False
    record_audit(
        connection,
        now_text,
        actor_user_id,
        _AUDIT[notice_type],
        "guardian_message",
        stored["id"],
        summary,
    )
    return True


def consider_late_notices(connection: sqlite3.Connection, now_text: str) -> int:
    """Send the third-late SMS when a resident's late outings in this
    academic year reach three.

    No guardian text on the first or second late, and none after the
    third. The count is late outings, not messages: still outside past
    grace, or returned after grace. A later late in the same year does
    not send it again.
    """
    rows = connection.execute(
        """
        SELECT DISTINCT
          outings.resident_id,
          hall_settings.academic_year_start,
          hall_settings.hall_name,
          hall_settings.third_late_sms_template
        FROM outings
        CROSS JOIN hall_settings
        WHERE outings.status = 'outside'
          AND outings.grace_ends_at < ?
          AND hall_settings.id = 'hall'
        """,
        (now_text,),
    ).fetchall()
    if not rows:
        return 0
    fresh = [row["resident_id"] for row in rows]
    return _send_third_late_notices(connection, now_text, fresh, settings=rows[0])


def _send_third_late_notices(
    connection: sqlite3.Connection,
    now_text: str,
    resident_ids: list[str],
    *,
    settings: sqlite3.Row | None = None,
) -> int:
    if not resident_ids:
        return 0
    if settings is None:
        settings = connection.execute(
            """
            SELECT academic_year_start, hall_name, third_late_sms_template
            FROM hall_settings WHERE id = 'hall'
            """
        ).fetchone()
    hall_day = clock.hall_calendar_date(now_text)
    opening = academic_year_opening(hall_day, settings["academic_year_start"])
    year_key = opening.isoformat()
    window_start = hall_date_start_utc(opening)
    marks = ",".join("?" for _ in resident_ids)
    # Only query residents who have not already received third_late this academic year
    # and whose late outing count in this academic year equals the threshold.
    due_rows = connection.execute(
        f"""
        SELECT
          outings.resident_id,
          COUNT(*) AS n,
          users.full_name AS resident_name,
          rooms.label AS room,
          residents.guardian_phone
        FROM outings
        JOIN residents ON residents.user_id = outings.resident_id
        JOIN users ON users.id = outings.resident_id
        JOIN rooms ON rooms.id = residents.room_id
        WHERE outings.resident_id IN ({marks})
          AND outings.grace_ends_at >= ?
          AND {LATE_OUTING_CLAUSE}
          AND NOT EXISTS (
            SELECT 1 FROM guardian_messages
            WHERE dedupe_key = 'third_late:' || outings.resident_id || ':' || ?
          )
        GROUP BY outings.resident_id
        HAVING COUNT(*) = ?
        """,
        (*resident_ids, window_start, now_text, year_key, _LATE_THRESHOLD),
    ).fetchall()
    sent = 0
    for person in due_rows:
        count = person["n"]
        body = fill_template(
            settings["third_late_sms_template"],
            {
                "resident_name": person["resident_name"],
                "room": person["room"],
                "hall_name": settings["hall_name"],
                "late_count": str(count),
                "academic_year": format_hall_day(opening),
            },
        )
        inserted = _insert_message(
            connection,
            outing_id=None,
            resident_id=person["resident_id"],
            permission_id=None,
            year_key=year_key,
            digest_hall_date=None,
            notice_type="third_late",
            phone=person["guardian_phone"],
            body=body,
            now_text=now_text,
            summary=(
                f"Third-late notice recorded for {person['resident_name']} "
                f"({count} late returns since {format_hall_day(opening)})."
            ),
        )
        if inserted:
            sent += 1
    return sent


def send_return_notice_if_due(
    connection: sqlite3.Connection,
    *,
    outing_id: str,
    now_text: str,
) -> bool:
    """After a return scan: send return notice only if a late notice was sent."""
    row = connection.execute(
        """
        SELECT
          outings.resident_id,
          users.full_name AS resident_name,
          rooms.label AS room,
          residents.guardian_phone,
          hall_settings.hall_name,
          hall_settings.return_sms_template
        FROM guardian_messages AS late_msg
        JOIN outings ON outings.id = late_msg.outing_id
        JOIN residents ON residents.user_id = outings.resident_id
        JOIN users ON users.id = outings.resident_id
        JOIN rooms ON rooms.id = residents.room_id
        JOIN hall_settings ON hall_settings.id = 'hall'
        WHERE late_msg.dedupe_key = 'late:' || ?
          AND late_msg.status = 'sent'
        """,
        (outing_id,),
    ).fetchone()
    if row is None:
        return False
    body = fill_template(
        row["return_sms_template"],
        {
            "resident_name": row["resident_name"],
            "room": row["room"],
            "returned_at_local": format_local_stamp(now_text),
            "hall_name": row["hall_name"],
        },
    )
    return _insert_message(
        connection,
        outing_id=outing_id,
        resident_id=row["resident_id"],
        permission_id=None,
        year_key=None,
        digest_hall_date=None,
        notice_type="return_notice",
        phone=row["guardian_phone"],
        body=body,
        now_text=now_text,
        summary=f"Return notice recorded for {row['resident_name']}.",
    )


def send_permission_approved_notice(
    connection: sqlite3.Connection,
    *,
    permission_id: str,
    now_text: str,
    actor_user_id: str | None,
) -> bool:
    """One guardian SMS per approved permission. A repeat does not send again."""
    row = connection.execute(
        """
        SELECT
          permissions.resident_id,
          permissions.type,
          permissions.departure_at,
          permissions.expected_return_at,
          users.full_name AS resident_name,
          rooms.label AS room,
          residents.guardian_phone,
          hall_settings.hall_name,
          hall_settings.permission_approved_sms_template
        FROM permissions
        JOIN residents ON residents.user_id = permissions.resident_id
        JOIN users ON users.id = permissions.resident_id
        JOIN rooms ON rooms.id = residents.room_id
        JOIN hall_settings ON hall_settings.id = 'hall'
        WHERE permissions.id = ? AND permissions.status = 'approved'
        """,
        (permission_id,),
    ).fetchone()
    if row is None:
        return False
    label = _PERMISSION_LABEL.get(row["type"], row["type"])
    body = fill_template(
        row["permission_approved_sms_template"],
        {
            "resident_name": row["resident_name"],
            "room": row["room"],
            "permission_type": label,
            "leave_local": format_local_stamp(row["departure_at"]),
            "return_local": format_local_stamp(row["expected_return_at"]),
            "hall_name": row["hall_name"],
        },
    )
    return _insert_message(
        connection,
        outing_id=None,
        resident_id=row["resident_id"],
        permission_id=permission_id,
        year_key=None,
        digest_hall_date=None,
        notice_type="permission_approved",
        phone=row["guardian_phone"],
        body=body,
        now_text=now_text,
        summary=f"Permission approval notice recorded for {row['resident_name']}.",
        actor_user_id=actor_user_id,
    )


def run_guest_digest(
    connection: sqlite3.Connection,
    *,
    now_text: str,
    actor_user_id: str | None,
) -> dict[str, object] | None:
    """Record one digest per office phone for this hall date.

    Returns None when nothing is sent: no phones, no new approvals, or this
    hall date already has a successful digest. A failed digest for the same
    day may be tried again. The hour setting is not a gate.
    """
    hall_day = clock.hall_calendar_date(now_text)
    hall_date = hall_day.isoformat()
    meta = connection.execute(
        """
        SELECT
          hs.hall_name,
          hs.office_sms_phones,
          hs.guest_digest_sms_template,
          EXISTS (
            SELECT 1 FROM guardian_messages
            WHERE notice_type = 'guest_digest'
              AND digest_hall_date = ?
              AND status = 'sent'
          ) AS already_sent,
          (
            SELECT MAX(created_at)
            FROM guardian_messages
            WHERE notice_type = 'guest_digest' AND status = 'sent'
          ) AS last_sent,
          (
            SELECT MIN(digest_hall_date)
            FROM guardian_messages
            WHERE notice_type = 'guest_digest' AND status = 'failed'
          ) AS earliest_failed
        FROM hall_settings AS hs
        WHERE hs.id = 'hall'
        """,
        (hall_date,),
    ).fetchone()
    if meta["already_sent"]:
        return None
    phones = [part for part in meta["office_sms_phones"].split("\n") if part]
    if not phones:
        return None
    last_sent = meta["last_sent"]
    if last_sent is not None:
        watermark = last_sent
        operator = ">"
    else:
        # No successful digest yet. If an earlier day failed, start at that
        # hall day so those approvals are not skipped forever.
        earliest_failed = meta["earliest_failed"]
        if earliest_failed is not None:
            watermark = hall_date_start_utc(date.fromisoformat(earliest_failed))
        else:
            watermark = hall_date_start_utc(hall_day)
        operator = ">="
    stays = connection.execute(
        f"""
        SELECT
          guest_stays.guest_name,
          users.full_name AS host_name,
          rooms.label AS room,
          guest_stays.guest_start_date,
          guest_stays.guest_end_date
        FROM guest_stays
        JOIN residents ON residents.user_id = guest_stays.host_resident_id
        JOIN users ON users.id = residents.user_id
        JOIN rooms ON rooms.id = residents.room_id
        WHERE guest_stays.status IN ('approved', 'departed')
          AND guest_stays.decided_at IS NOT NULL
          AND guest_stays.decided_at {operator} ?
          AND guest_stays.decided_at <= ?
        ORDER BY guest_stays.decided_at, guest_stays.id
        """,
        (watermark, now_text),
    ).fetchall()
    if not stays:
        return None
    lines = [
        (
            f"{row['guest_name']}, {row['host_name']} ({row['room']}), "
            f"{format_hall_day(date.fromisoformat(row['guest_start_date']))} to "
            f"{format_hall_day(date.fromisoformat(row['guest_end_date']))}"
        )
        for row in stays
    ]
    body, truncated = compose_digest_body(
        meta["guest_digest_sms_template"],
        {"hall_name": meta["hall_name"], "hall_date": format_hall_day(hall_day)},
        lines,
    )
    driver = get_settings().sms_driver
    if driver == "mock":
        status, reference, error = _mock_send(body)
    else:
        status, reference, error = (
            "failed",
            None,
            "Live SMS driver is not configured in this build.",
        )
    placeholders = ", ".join(
        "(?, NULL, NULL, NULL, NULL, ?, 'guest_digest', ?, ?, ?, ?, ?, ?, ?, ?)"
        for _ in phones
    )
    insert_params: list[object] = []
    for phone in phones:
        insert_params.extend(
            (
                str(uuid.uuid4()),
                hall_date,
                f"digest:{hall_date}:{phone}",
                phone,
                body,
                driver,
                status,
                reference,
                error,
                now_text,
            )
        )
    stored_rows = connection.execute(
        f"""
        INSERT INTO guardian_messages (
          id, outing_id, resident_id, permission_id, year_key, digest_hall_date,
          notice_type, dedupe_key, recipient_phone, body,
          driver, status, provider_reference, error, created_at
        ) VALUES {placeholders}
        ON CONFLICT (dedupe_key) DO UPDATE SET
          body = excluded.body,
          driver = excluded.driver,
          status = excluded.status,
          provider_reference = excluded.provider_reference,
          error = excluded.error,
          created_at = excluded.created_at
        WHERE guardian_messages.status = 'failed'
        RETURNING id
        """,
        insert_params,
    ).fetchall()
    if not stored_rows:
        return None
    summary = f"Guest approval digest recorded for {format_hall_day(hall_day)}."
    record_audits(
        connection,
        [
            (now_text, actor_user_id, _AUDIT["guest_digest"], "guardian_message", r["id"], summary, None)
            for r in stored_rows
        ],
    )
    return {
        "hall_date": hall_date,
        "stay_count": len(stays),
        "message_count": len(stored_rows),
        "truncated": truncated,
    }
