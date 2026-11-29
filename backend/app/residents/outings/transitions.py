"""Compare-and-set writes for outings.status.

The allowed pairs are the lifecycle. A move that is not in the table is refused
before any row changes. Presence on the resident row is not a status of this table.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping, Sequence

ALLOWED_OUTING_TRANSITIONS: frozenset[tuple[str, str]] = frozenset(
    {
        ("planned", "cancelled"),
        ("planned", "outside"),
        ("outside", "returned"),
    }
)

_FIELDS = frozenset(
    {
        "cancelled_at",
        "exited_at",
        "exit_recorded_by",
        "returned_at",
        "return_recorded_by",
    }
)
_BEFORE = frozenset({"expected_return_at"})
_RETURNING = "id, place, status"


class TransitionRefused(Exception):
    """This from/to pair is not an allowed outing move."""

    def __init__(self, from_status: str, to_status: str) -> None:
        self.from_status = from_status
        self.to_status = to_status
        super().__init__(f"{from_status} -> {to_status}")


def move_outings(
    connection: sqlite3.Connection,
    *,
    from_statuses: Sequence[str],
    to_status: str,
    updated_at: str,
    outing_id: str | None = None,
    resident_id: str | None = None,
    before_column: str | None = None,
    before_instant: str | None = None,
    fields: Mapping[str, object] | None = None,
) -> list[sqlite3.Row]:
    """Set status where the row is still one of from_statuses."""
    sources = tuple(from_statuses)
    if not sources:
        raise ValueError("from_statuses is empty")
    if outing_id is None and resident_id is None:
        raise ValueError("outing_id or resident_id")
    for source in sources:
        if (source, to_status) not in ALLOWED_OUTING_TRANSITIONS:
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
    if outing_id is not None:
        where.append("id = ?")
        params.append(outing_id)
    if resident_id is not None:
        where.append("resident_id = ?")
        params.append(resident_id)
    if before_column is not None:
        where.append(f"{before_column} < ?")
        params.append(before_instant)
    return list(
        connection.execute(
            f"""
            UPDATE outings
            SET {", ".join(set_sql)}
            WHERE {" AND ".join(where)}
            RETURNING {_RETURNING}
            """,
            params,
        ).fetchall()
    )
