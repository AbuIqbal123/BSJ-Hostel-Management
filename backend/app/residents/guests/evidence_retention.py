"""Guest evidence retention: delete stored guest ID and payment blobs.

Stay metadata and audit rows stay. The internal cron purges stays that ended
past the retention window; offboard and self-delete purge one host at once.
"""

from __future__ import annotations

import sqlite3
from datetime import timedelta

from app.shared import clock
from app.shared.config import get_settings

_ENDED = ("departed", "rejected", "cancelled")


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
