"""Late guardian SMS/push and guest evidence retention.

Register reads, gate returns, and the internal cron share one runner so a
machine that auto-stops still gets notices when GitHub Actions wakes it.
"""

from __future__ import annotations

import sqlite3
from datetime import timedelta

from app.residents.notifications.records import record_late_outings
from app.shared import clock, push
from app.shared.config import get_settings
from app.shared.sms import consider_late_notices

_ENDED = ("departed", "rejected", "cancelled")


def run_late_notices(connection: sqlite3.Connection) -> None:
    """Record due late notices and push. Safe to call concurrently and repeatedly."""
    now_text = clock.format_instant(clock.utc_now())
    consider_late_notices(connection, now_text)
    jobs = record_late_outings(connection, now_text)
    connection.commit()
    push.dispatch(jobs)


def purge_guest_evidence_blobs(
    connection: sqlite3.Connection,
    *,
    now_text: str | None = None,
    retention_days: int | None = None,
    host_resident_id: str | None = None,
) -> dict[str, int]:
    """Delete guest identity and payment evidence blobs; keep stay metadata and audit.

    When `host_resident_id` is set (offboard / self-delete), purge that host's
    stay blobs immediately. Otherwise delete blobs for ended stays older than
    the retention window.
    """
    days = (
        get_settings().guest_evidence_retention_days
        if retention_days is None
        else retention_days
    )
    if days < 0:
        raise ValueError("guest_evidence_retention_days must be >= 0")
    when = now_text or clock.format_instant(clock.utc_now())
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
    identity = 0
    payment = 0
    for stay_id in stay_ids:
        cur = connection.execute(
            "DELETE FROM guest_stay_identity_documents WHERE guest_stay_id = ?",
            (stay_id,),
        )
        identity += cur.rowcount
        cur = connection.execute(
            "DELETE FROM guest_stay_payment_evidence WHERE guest_stay_id = ?",
            (stay_id,),
        )
        payment += cur.rowcount
    return {"stays": len(stay_ids), "identity_blobs": identity, "payment_blobs": payment}


def run_scheduled_maintenance(connection: sqlite3.Connection) -> dict[str, object]:
    """Late notices plus retention purge. Idempotent."""
    run_late_notices(connection)
    purged = purge_guest_evidence_blobs(connection)
    connection.commit()
    return {"late_notices": "ok", "purged": purged}
