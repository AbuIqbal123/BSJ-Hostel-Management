"""One compare-and-set writer for a table whose `status` follows an allowed-pairs table.

Outings, permissions, and guest stays each keep their own allowed pairs, the
columns a move may also set, and the filters they accept. This module only
checks the pair, builds the UPDATE, and returns the moved rows. A move that is
not in the table is refused before any row changes. Callers still decide the
HTTP error when zero rows match.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Collection, Mapping, Sequence


class TransitionRefused(Exception):
    """This from/to pair is not an allowed status move for the table."""

    def __init__(self, from_status: str, to_status: str) -> None:
        self.from_status = from_status
        self.to_status = to_status
        super().__init__(f"{from_status} -> {to_status}")


def move_status(
    connection: sqlite3.Connection,
    *,
    table: str,
    allowed: Collection[tuple[str, str]],
    settable: Collection[str],
    returning: str,
    from_statuses: Sequence[str],
    to_status: str,
    updated_at: str,
    match: Sequence[tuple[str, object]] = (),
    match_in: tuple[str, Sequence[object]] | None = None,
    conditions: Sequence[str] = (),
    condition_params: Sequence[object] = (),
    fields: Mapping[str, object] | None = None,
) -> list[sqlite3.Row]:
    """Set status where the row is still one of from_statuses.

    `match` is (SQL condition with one `?`, value) pairs, in WHERE order.
    `match_in` is an optional `(column, values)` tuple for chunked `IN (...)`.
    `conditions` are fixed SQL fragments with optional `condition_params`.
    Both come from the calling module, never from a request.
    """
    sources = tuple(from_statuses)
    if not sources:
        raise ValueError("from_statuses is empty")
    for source in sources:
        if (source, to_status) not in allowed:
            raise TransitionRefused(source, to_status)
    assignments = dict(fields or {})
    if set(assignments) - set(settable):
        raise ValueError("unknown column")
    set_sql = ["status = ?", "updated_at = ?"]
    base_params: list[object] = [to_status, updated_at]
    for name in sorted(assignments):
        set_sql.append(f"{name} = ?")
        base_params.append(assignments[name])
    where = [f"status IN ({', '.join('?' for _ in sources)})"]
    base_params.extend(sources)
    for condition, value in match:
        where.append(condition)
        base_params.append(value)
    where.extend(conditions)
    base_params.extend(condition_params)
    if match_in is None:
        return list(
            connection.execute(
                f"""
                UPDATE {table}
                SET {", ".join(set_sql)}
                WHERE {" AND ".join(where)}
                RETURNING {returning}
                """,
                base_params,
            ).fetchall()
        )
    column, raw_values = match_in
    values = list(raw_values)
    if not values:
        return []
    moved: list[sqlite3.Row] = []
    for start in range(0, len(values), 100):
        chunk = values[start : start + 100]
        marks = ", ".join("?" for _ in chunk)
        moved.extend(
            connection.execute(
                f"""
                UPDATE {table}
                SET {", ".join(set_sql)}
                WHERE {" AND ".join([*where, f"{column} IN ({marks})"])}
                RETURNING {returning}
                """,
                [*base_params, *chunk],
            ).fetchall()
        )
    return moved
