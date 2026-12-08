"""Compare-and-set writes for permissions.status.

The allowed pairs are the lifecycle. A move that is not in the table is refused
before any row changes. Callers still decide the HTTP error when zero rows match.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Mapping, Sequence

from app.shared.status_moves import TransitionRefused as TransitionRefused
from app.shared.status_moves import move_status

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
_RETURNING = "id, type, short_place, resident_id, status, decided_by"


def move_permissions(
    connection: sqlite3.Connection,
    *,
    from_statuses: Sequence[str],
    to_status: str,
    updated_at: str,
    permission_id: str | None = None,
    resident_id: str | None = None,
    resident_ids: Sequence[str] | None = None,
    permission_type: str | None = None,
    before_column: str | None = None,
    before_instant: str | None = None,
    conditions: Sequence[str] = (),
    condition_params: Sequence[object] = (),
    fields: Mapping[str, object] | None = None,
) -> list[sqlite3.Row]:
    """Set status where the row is still one of from_statuses.

    Optional filters keep the compare-and-set to one permission, one resident,
    one type, or rows whose before_column is earlier than before_instant.
    """
    if (before_column is None) != (before_instant is None):
        raise ValueError("before_column and before_instant are set together")
    if before_column is not None and before_column not in _BEFORE:
        raise ValueError("before_column")
    match: list[tuple[str, object]] = []
    if permission_id is not None:
        match.append(("id = ?", permission_id))
    if resident_id is not None:
        match.append(("resident_id = ?", resident_id))
    if permission_type is not None:
        match.append(("type = ?", permission_type))
    if before_column is not None:
        match.append((f"{before_column} < ?", before_instant))
    return move_status(
        connection,
        table="permissions",
        allowed=ALLOWED_PERMISSION_TRANSITIONS,
        settable=_FIELDS,
        returning=_RETURNING,
        from_statuses=from_statuses,
        to_status=to_status,
        updated_at=updated_at,
        match=match,
        match_in=("resident_id", resident_ids) if resident_ids is not None else None,
        conditions=conditions,
        condition_params=condition_params,
        fields=fields,
    )


_EXPIRY_CONDITION = """(
  (status = 'approved' AND expected_return_at < ?)
  OR (
    status = 'pending' AND (
      (type = 'late_night' AND departure_at < ?)
      OR (
        type = 'home_going' AND (
          (date(datetime(departure_at, '+330 minutes')) = date(datetime(expected_return_at, '+330 minutes')) AND expected_return_at < ?)
          OR (date(datetime(departure_at, '+330 minutes')) != date(datetime(expected_return_at, '+330 minutes')) AND departure_at < ?)
        )
      )
    )
  )
)"""


def expire_permissions(
    connection: sqlite3.Connection,
    *,
    now_text: str,
    pending_cutoff: str,
    resident_id: str | None = None,
    permission_id: str | None = None,
) -> list[sqlite3.Row]:
    """Expire approved and pending permissions in one status move."""
    return move_permissions(
        connection,
        from_statuses=("approved", "pending"),
        to_status="expired",
        updated_at=now_text,
        permission_id=permission_id,
        resident_id=resident_id,
        conditions=(_EXPIRY_CONDITION,),
        condition_params=(now_text, pending_cutoff, now_text, pending_cutoff),
    )
