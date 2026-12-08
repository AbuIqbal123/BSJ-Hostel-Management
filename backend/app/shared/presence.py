"""One compare-and-set writer for a resident's inside/outside presence.

Gate exit, gate return, and residency end all move presence through this
module. A pair that is not inside↔outside (or the same value, kept as an
idempotent confirm) is refused before any row changes.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence


class PresenceRefused(Exception):
    """This from/to pair is not an allowed presence move."""

    def __init__(self, from_presence: str, to_presence: str) -> None:
        self.from_presence = from_presence
        self.to_presence = to_presence
        super().__init__(f"{from_presence} -> {to_presence}")


_ALLOWED = frozenset(
    {
        ("inside", "outside"),
        ("outside", "inside"),
        ("inside", "inside"),
        ("outside", "outside"),
    }
)


def move_presence(
    connection: sqlite3.Connection,
    *,
    from_presence: str,
    to_presence: str,
    updated_at: str,
    user_id: str | None = None,
    outing_id: str | None = None,
) -> list[sqlite3.Row]:
    """Set presence where the row is still from_presence.

    Pass either `user_id` or `outing_id` (resident of that outing), not both.
    """
    if (from_presence, to_presence) not in _ALLOWED:
        raise PresenceRefused(from_presence, to_presence)
    if (user_id is None) == (outing_id is None):
        raise ValueError("pass user_id or outing_id")
    if user_id is not None:
        where = "user_id = ?"
        key: object = user_id
    else:
        where = "user_id = (SELECT resident_id FROM outings WHERE id = ?)"
        key = outing_id
    return list(
        connection.execute(
            f"""
            UPDATE residents
            SET presence = ?, updated_at = ?
            WHERE presence = ? AND {where}
            RETURNING user_id, presence
            """,
            (to_presence, updated_at, from_presence, key),
        ).fetchall()
    )


def move_presence_many(
    connection: sqlite3.Connection,
    *,
    from_presence: str,
    to_presence: str,
    updated_at: str,
    user_ids: Sequence[str],
) -> list[sqlite3.Row]:
    """Batch compare-and-set presence update for multiple residents."""
    if (from_presence, to_presence) not in _ALLOWED:
        raise PresenceRefused(from_presence, to_presence)
    ids = list(user_ids)
    if not ids:
        return []
    moved: list[sqlite3.Row] = []
    for start in range(0, len(ids), 100):
        chunk = ids[start : start + 100]
        marks = ", ".join("?" for _ in chunk)
        moved.extend(
            connection.execute(
                f"""
                UPDATE residents
                SET presence = ?, updated_at = ?
                WHERE presence = ? AND user_id IN ({marks})
                RETURNING user_id, presence
                """,
                [to_presence, updated_at, from_presence, *chunk],
            ).fetchall()
        )
    return moved
