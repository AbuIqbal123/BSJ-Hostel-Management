"""Guardian and office SMS. Development uses the mock driver only.

dedupe_key text is fixed by the CHECK on guardian_messages (migration 0029).
A second insert of the same key does nothing, except a guest digest may
replace a failed row for that phone and hall date.
"""

from __future__ import annotations

import sqlite3
import uuid
from datetime import date, datetime

from app.shared import clock
from app.shared.audit import record_audit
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
    """Send late notices for outside outings whose grace has ended.

    A resident whose new late notice brings this academic year's count to
    three or more gets one third-late SMS for that year. A later late notice
    does not send it again.
    """
    rows = connection.execute(
        """
        SELECT
          outings.id AS outing_id,
          outings.resident_id,
          outings.expected_return_at,
          users.full_name AS resident_name,
          rooms.label AS room,
          residents.guardian_phone,
          hall_settings.hall_name,
          hall_settings.late_sms_template
        FROM outings
        JOIN residents ON residents.user_id = outings.resident_id
        JOIN users ON users.id = outings.resident_id
        JOIN rooms ON rooms.id = residents.room_id
        JOIN hall_settings ON hall_settings.id = 'hall'
        WHERE outings.status = 'outside'
          AND outings.grace_ends_at < ?
          AND NOT EXISTS (
            SELECT 1 FROM guardian_messages
            WHERE outing_id = outings.id AND notice_type = 'late_notice'
          )
        """,
        (now_text,),
    ).fetchall()
    sent = 0
    fresh: list[str] = []
    for row in rows:
        local_expected = format_local_stamp(row["expected_return_at"])
        body = fill_template(
            row["late_sms_template"],
            {
                "resident_name": row["resident_name"],
                "room": row["room"],
                "expected_return_local": local_expected,
                "hall_name": row["hall_name"],
            },
        )
        inserted = _insert_message(
            connection,
            outing_id=row["outing_id"],
            resident_id=row["resident_id"],
            permission_id=None,
            year_key=None,
            digest_hall_date=None,
            notice_type="late_notice",
            phone=row["guardian_phone"],
            body=body,
            now_text=now_text,
            summary=f"Late notice recorded for {row['resident_name']}.",
        )
        if inserted:
            sent += 1
            fresh.append(row["resident_id"])
    if fresh:
        _send_third_late_notices(connection, now_text, fresh)
    return sent


def _send_third_late_notices(
    connection: sqlite3.Connection, now_text: str, resident_ids: list[str]
) -> None:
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
    people = connection.execute(
        f"""
        SELECT
          residents.user_id AS resident_id,
          users.full_name AS resident_name,
          rooms.label AS room,
          residents.guardian_phone
        FROM residents
        JOIN users ON users.id = residents.user_id
        JOIN rooms ON rooms.id = residents.room_id
        WHERE residents.user_id IN ({marks})
        """,
        resident_ids,
    ).fetchall()
    for person in people:
        count = connection.execute(
            """
            SELECT COUNT(*) AS n
            FROM guardian_messages
            WHERE resident_id = ?
              AND notice_type = 'late_notice'
              AND created_at >= ?
            """,
            (person["resident_id"], window_start),
        ).fetchone()["n"]
        if count < _LATE_THRESHOLD:
            continue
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
        _insert_message(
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


def send_return_notice_if_due(
    connection: sqlite3.Connection,
    *,
    outing_id: str,
    now_text: str,
) -> bool:
    """After a return scan: send return notice only if a late notice was sent."""
    late = connection.execute(
        """
        SELECT status
        FROM guardian_messages
        WHERE outing_id = ? AND notice_type = 'late_notice'
        """,
        (outing_id,),
    ).fetchone()
    if late is None or late["status"] != "sent":
        return False
    row = connection.execute(
        """
        SELECT
          outings.resident_id,
          users.full_name AS resident_name,
          rooms.label AS room,
          residents.guardian_phone,
          hall_settings.hall_name,
          hall_settings.return_sms_template
        FROM outings
        JOIN residents ON residents.user_id = outings.resident_id
        JOIN users ON users.id = outings.resident_id
        JOIN rooms ON rooms.id = residents.room_id
        JOIN hall_settings ON hall_settings.id = 'hall'
        WHERE outings.id = ?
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
    already_sent = connection.execute(
        """
        SELECT 1 FROM guardian_messages
        WHERE notice_type = 'guest_digest'
          AND digest_hall_date = ?
          AND status = 'sent'
        LIMIT 1
        """,
        (hall_date,),
    ).fetchone()
    if already_sent is not None:
        return None
    settings = connection.execute(
        """
        SELECT hall_name, office_sms_phones, guest_digest_sms_template
        FROM hall_settings WHERE id = 'hall'
        """
    ).fetchone()
    phones = [part for part in settings["office_sms_phones"].split("\n") if part]
    if not phones:
        return None
    last_sent = connection.execute(
        """
        SELECT MAX(created_at) AS at
        FROM guardian_messages
        WHERE notice_type = 'guest_digest' AND status = 'sent'
        """
    ).fetchone()["at"]
    if last_sent is not None:
        watermark = last_sent
        operator = ">"
    else:
        # No successful digest yet. If an earlier day failed, start at that
        # hall day so those approvals are not skipped forever.
        earliest_failed = connection.execute(
            """
            SELECT MIN(digest_hall_date) AS day
            FROM guardian_messages
            WHERE notice_type = 'guest_digest' AND status = 'failed'
            """
        ).fetchone()["day"]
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
        settings["guest_digest_sms_template"],
        {"hall_name": settings["hall_name"], "hall_date": format_hall_day(hall_day)},
        lines,
    )
    recorded = 0
    for phone in phones:
        inserted = _insert_message(
            connection,
            outing_id=None,
            resident_id=None,
            permission_id=None,
            year_key=None,
            digest_hall_date=hall_date,
            notice_type="guest_digest",
            phone=phone,
            body=body,
            now_text=now_text,
            summary=f"Guest approval digest recorded for {format_hall_day(hall_day)}.",
            actor_user_id=actor_user_id,
        )
        if inserted:
            recorded += 1
    if recorded == 0:
        return None
    return {
        "hall_date": hall_date,
        "stay_count": len(stays),
        "message_count": recorded,
        "truncated": truncated,
    }
