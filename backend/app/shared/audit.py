"""One writer for audit_log rows."""

from __future__ import annotations

import sqlite3
import uuid
from collections.abc import Sequence

_AUDIT_BATCH_CHUNK = 100


def record_audit(
    connection: sqlite3.Connection,
    occurred_at: str,
    actor_user_id: str | None,
    action: str,
    entity_type: str,
    entity_id: str,
    summary: str,
    detail: str | None = None,
) -> None:
    connection.execute(
        """
        INSERT INTO audit_log (
          id, occurred_at, actor_user_id, action, entity_type, entity_id, summary, detail
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            str(uuid.uuid4()),
            occurred_at,
            actor_user_id,
            action,
            entity_type,
            entity_id,
            summary,
            detail,
        ),
    )


def record_audits(
    connection: sqlite3.Connection,
    entries: Sequence[
        tuple[str, str | None, str, str, str, str]
        | tuple[str, str | None, str, str, str, str, str | None]
    ],
) -> None:
    """Batch-insert audit_log entries in chunks of 100 rows."""
    if not entries:
        return
    if len(entries) == 1:
        record_audit(connection, *entries[0])
        return
    for start in range(0, len(entries), _AUDIT_BATCH_CHUNK):
        chunk = entries[start : start + _AUDIT_BATCH_CHUNK]
        placeholders = ", ".join("(?, ?, ?, ?, ?, ?, ?, ?)" for _ in chunk)
        params: list[object] = []
        for entry in chunk:
            occurred_at, actor_user_id, action, entity_type, entity_id, summary = entry[:6]
            detail = entry[6] if len(entry) == 7 else None
            params.extend(
                (
                    str(uuid.uuid4()),
                    occurred_at,
                    actor_user_id,
                    action,
                    entity_type,
                    entity_id,
                    summary,
                    detail,
                )
            )
        connection.execute(
            f"""
            INSERT INTO audit_log (
              id, occurred_at, actor_user_id, action, entity_type, entity_id, summary, detail
            ) VALUES {placeholders}
            """,
            params,
        )
