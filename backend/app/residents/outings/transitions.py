"""Compare-and-set writes for outings.status.

The allowed pairs are the lifecycle. A move that is not in the table is refused
before any row changes. Presence on the resident row is not a status of this table.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping, Sequence

from app.shared.status_moves import TransitionRefused as TransitionRefused
from app.shared.status_moves import move_status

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


def move_outings(
    connection: sqlite3.Connection,
    *,
    from_statuses: Sequence[str],
    to_status: str,
    updated_at: str,
    outing_id: str | None = None,
    resident_id: str | None = None,
    resident_ids: Sequence[str] | None = None,
    before_column: str | None = None,
    before_instant: str | None = None,
    fields: Mapping[str, object] | None = None,
) -> list[sqlite3.Row]:
    """Set status where the row is still one of from_statuses."""
    if outing_id is None and resident_id is None and resident_ids is None:
        raise ValueError("outing_id, resident_id, or resident_ids")
    if (before_column is None) != (before_instant is None):
        raise ValueError("before_column and before_instant are set together")
    if before_column is not None and before_column not in _BEFORE:
        raise ValueError("before_column")
    match: list[tuple[str, object]] = []
    if outing_id is not None:
        match.append(("id = ?", outing_id))
    if resident_id is not None:
        match.append(("resident_id = ?", resident_id))
    if before_column is not None:
        match.append((f"{before_column} < ?", before_instant))
    return move_status(
        connection,
        table="outings",
        allowed=ALLOWED_OUTING_TRANSITIONS,
        settable=_FIELDS,
        returning=_RETURNING,
        from_statuses=from_statuses,
        to_status=to_status,
        updated_at=updated_at,
        match=match,
        match_in=("resident_id", resident_ids) if resident_ids is not None else None,
        fields=fields,
    )
