"""Late guardian SMS/push, and the internal cron's scheduled maintenance.

Register reads and the internal cron share one runner, so notices still go
out when nobody opens the register. The cron also runs guest evidence
retention, which the guests area owns.
"""

from __future__ import annotations

import sqlite3

from app.residents.guests.evidence_retention import purge_guest_evidence_blobs
from app.residents.notifications.records import record_late_outings
from app.shared import clock, push
from app.shared.sms import consider_late_notices


def run_late_notices(connection: sqlite3.Connection) -> None:
    """Record due late notices and push. Safe to call concurrently and repeatedly."""
    now_text = clock.format_instant(clock.utc_now())
    consider_late_notices(connection, now_text)
    jobs = record_late_outings(connection, now_text)
    connection.commit()
    push.dispatch(jobs)


def run_scheduled_maintenance(connection: sqlite3.Connection) -> dict[str, object]:
    """Late notices plus retention purge. Idempotent."""
    run_late_notices(connection)
    purged = purge_guest_evidence_blobs(connection)
    connection.commit()
    return {"late_notices": "ok", "purged": purged}
