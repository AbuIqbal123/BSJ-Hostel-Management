"""Compare-and-set writes for permissions.status.

The allowed pairs are the lifecycle. A move that is not in the table is refused
before any row changes. Callers still decide the HTTP error when zero rows match.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping, Sequence

ALLOWED_PERMISSION_TRANSITIONS: frozenset[tuple[str, str]] = frozenset(
    {
        ("pending", "cancelled"),
        ("approved", "cancelled"),
        ("pending", "approved"),
        ("pending", "rejected"),
        ("approved", "expired"),
        ("pending", "expired"),
        ("approved", "in_use"),
        ("in_use", "completed"),
    }
)

_FIELDS = frozenset({"decided_by", "decided_at", "decision_note"})
_BEFORE = frozenset({"expected_return_at", "departure_at"})
_RETURNING = "id, type, short_place, resident_id, status"


class TransitionRefused(Exception):
    """This from/to pair is not an allowed permission move."""

    def __init__(self, from_status: str, to_status: str) -> None:
        self.from_status = from_status
        self.to_status = to_status
        super().__init__(f"{from_status} -> {to_status}")


def move_permissions(
    connection: sqlite3.Connection,
    *,
    from_statuses: Sequence[str],
    to_status: str,
    updated_at: str,
    permission_id: str | None = None,
    resident_id: str | None = None,
    permission_type: str | None = None,
    before_column: str | None = None,
    before_instant: str | None = None,
    fields: Mapping[str, object] | None = None,
) -> list[sqlite3.Row]:
    """Set status where the row is still one of from_statuses.

    Optional filters keep the compare-and-set to one permission, one resident,
    one type, or rows whose before_column is earlier than before_instant.
    """
    sources = tuple(from_statuses)
    if not sources:
        raise ValueError("from_statuses is empty")
    for source in sources:
        if (source, to_status) not in ALLOWED_PERMISSION_TRANSITIONS:
            raise TransitionRefused(source, to_status)
    if (before_column is None) != (before_instant is None):
        raise ValueError("before_column and before_instant are set together")
    if before_column is not None and before_column not in _BEFORE:
        raise ValueError("before_column")
    assignments = dict(fields or {})
    if set(assignments) - _FIELDS:
        raise ValueError("unknown column")
    set_sql = ["status = ?", "updated_at = ?"]
    params: list[object] = [to_status, updated_at]
    for name in sorted(assignments):
        set_sql.append(f"{name} = ?")
        params.append(assignments[name])
    where = [f"status IN ({', '.join('?' for _ in sources)})"]
    params.extend(sources)
    if permission_id is not None:
        where.append("id = ?")
        params.append(permission_id)
    if resident_id is not None:
        where.append("resident_id = ?")
        params.append(resident_id)
    if permission_type is not None:
        where.append("type = ?")
        params.append(permission_type)
    if before_column is not None:
        where.append(f"{before_column} < ?")
        params.append(before_instant)
    return list(
        connection.execute(
            f"""
            UPDATE permissions
            SET {", ".join(set_sql)}
            WHERE {" AND ".join(where)}
            RETURNING {_RETURNING}
            """,
            params,
        ).fetchall()
    )
