"""Late guardian SMS/push and guest evidence retention.

Register reads, gate returns, and the internal cron share one runner so a
machine that auto-stops still gets notices when GitHub Actions wakes it.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence
from datetime import timedelta

from app.residents.notifications.records import record_late_outings
from app.shared import clock, push
from app.shared.config import get_settings
from app.shared.sms import _send_third_late_notices

_ENDED = ("departed", "rejected", "cancelled")


def collect_late_notices(
    connection: sqlite3.Connection, now_text: str
) -> tuple[int, list[push.PushJob]]:
    """Record due third-late SMS and resident_late notifications, returning push jobs."""
    rows = connection.execute(
        """
        SELECT
          outings.id,
          outings.resident_id,
          outings.grace_ends_at,
          outings.place,
          users.full_name,
          rooms.label AS room_label,
          hall_settings.academic_year_start,
          hall_settings.hall_name,
          hall_settings.third_late_sms_template,
          EXISTS (
            SELECT 1 FROM resident_notifications AS rn
            WHERE rn.kind = 'resident_late' AND rn.record_id = outings.id
          ) AS has_late_notif
        FROM outings
        JOIN users ON users.id = outings.resident_id
        JOIN residents ON residents.user_id = outings.resident_id
        JOIN rooms ON rooms.id = residents.room_id
        CROSS JOIN hall_settings
        WHERE outings.status = 'outside'
          AND outings.grace_ends_at < ?
          AND hall_settings.id = 'hall'
        """,
        (now_text,),
    ).fetchall()
    if not rows:
        return 0, []
    resident_ids = list(dict.fromkeys(row["resident_id"] for row in rows))
    sent = _send_third_late_notices(connection, now_text, resident_ids, settings=rows[0])
    unnotified = [row for row in rows if not row["has_late_notif"]]
    jobs = record_late_outings(connection, now_text, late_rows=unnotified)
    return sent, jobs


def run_late_notices(connection: sqlite3.Connection) -> None:
    """Record due late notices and push. Safe to call concurrently and repeatedly."""
    now_text = clock.format_instant(clock.utc_now())
    sent, jobs = collect_late_notices(connection, now_text)
    if sent > 0 or jobs:
        connection.commit()
    push.dispatch(jobs)


def purge_guest_evidence_blobs(
    connection: sqlite3.Connection,
    *,
    now_text: str | None = None,
    retention_days: int | None = None,
    host_resident_id: str | None = None,
    host_resident_ids: Sequence[str] | None = None,
) -> dict[str, int]:
    """Delete guest identity and payment evidence blobs; keep stay metadata and audit.

    When `host_resident_id` or `host_resident_ids` is set (offboard / self-delete),
    purge those hosts' stay blobs immediately. Otherwise delete blobs for ended
    stays older than the retention window.
    """
    days = (
        get_settings().guest_evidence_retention_days
        if retention_days is None
        else retention_days
    )
    if days < 0:
        raise ValueError("guest_evidence_retention_days must be >= 0")
    when = now_text or clock.format_instant(clock.utc_now())
    if host_resident_ids is not None:
        ids = list(host_resident_ids)
        if not ids:
            return {"stays": 0, "identity_blobs": 0, "payment_blobs": 0}
        stay_ids: list[str] = []
        for start in range(0, len(ids), 100):
            chunk = ids[start : start + 100]
            marks = ", ".join("?" for _ in chunk)
            stay_ids.extend(
                row[0]
                for row in connection.execute(
                    f"SELECT id FROM guest_stays WHERE host_resident_id IN ({marks})",
                    chunk,
                ).fetchall()
            )
    else:
        if host_resident_id is not None:
            stay_filter = "host_resident_id = ?"
            params: list[object] = [host_resident_id]
        else:
            cutoff = clock.format_instant(clock.parse_instant(when) - timedelta(days=days))
            stay_filter = f"""
                status IN ({", ".join("?" for _ in _ENDED)})
                AND CASE
                  WHEN status = 'departed' AND departed_at IS NOT NULL THEN departed_at
                  ELSE updated_at
                END <= ?
            """
            params = [*_ENDED, cutoff]

        stay_ids = [
            row[0]
            for row in connection.execute(
                f"SELECT id FROM guest_stays WHERE {stay_filter}",
                params,
            ).fetchall()
        ]
    if not stay_ids:
        return {"stays": 0, "identity_blobs": 0, "payment_blobs": 0}
    identity = 0
    payment = 0
    for start in range(0, len(stay_ids), 400):
        chunk = stay_ids[start : start + 400]
        marks = ", ".join("?" for _ in chunk)
        cur = connection.execute(
            f"DELETE FROM guest_stay_identity_documents WHERE guest_stay_id IN ({marks})",
            chunk,
        )
        identity += cur.rowcount
        cur = connection.execute(
            f"DELETE FROM guest_stay_payment_evidence WHERE guest_stay_id IN ({marks})",
            chunk,
        )
        payment += cur.rowcount
    return {"stays": len(stay_ids), "identity_blobs": identity, "payment_blobs": payment}


def run_scheduled_maintenance(connection: sqlite3.Connection) -> dict[str, object]:
    """Late notices plus retention purge. Idempotent."""
    run_late_notices(connection)
    purged = purge_guest_evidence_blobs(connection)
    connection.commit()
    return {"late_notices": "ok", "purged": purged}
