"""The shared compare-and-set status writer behind outings, permissions, and guest stays."""

from __future__ import annotations

import sqlite3

import pytest

from app.shared.status_moves import TransitionRefused, move_status

ALLOWED = frozenset({("pending", "approved"), ("approved", "done")})


@pytest.fixture
def connection() -> sqlite3.Connection:
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute(
        "CREATE TABLE things (id TEXT PRIMARY KEY, owner TEXT, status TEXT, "
        "updated_at TEXT, note TEXT, flagged INTEGER)"
    )
    db.executemany(
        "INSERT INTO things VALUES (?, ?, ?, 't0', NULL, ?)",
        [("a", "x", "pending", 0), ("b", "x", "pending", 1), ("c", "y", "pending", 0)],
    )
    return db


def _move(connection, **kwargs):
    base = dict(
        table="things",
        allowed=ALLOWED,
        settable={"note"},
        returning="id, status",
        to_status="approved",
        from_statuses=("pending",),
        updated_at="t1",
    )
    base.update(kwargs)
    return move_status(connection, **base)


def _statuses(connection) -> dict[str, str]:
    return {row["id"]: row["status"] for row in connection.execute("SELECT id, status FROM things")}


def test_allowed_move_sets_status_fields_and_returns_rows(connection) -> None:
    rows = _move(connection, match=[("owner = ?", "x")], fields={"note": "ok"})
    assert sorted(row["id"] for row in rows) == ["a", "b"]
    assert _statuses(connection) == {"a": "approved", "b": "approved", "c": "pending"}
    moved = connection.execute("SELECT updated_at, note FROM things WHERE id = 'a'").fetchone()
    assert tuple(moved) == ("t1", "ok")


def test_conditions_narrow_the_move(connection) -> None:
    rows = _move(connection, match=[("owner = ?", "x")], conditions=["flagged = 1"])
    assert [row["id"] for row in rows] == ["b"]


def test_row_no_longer_in_a_source_status_is_left(connection) -> None:
    _move(connection, match=[("id = ?", "a")])
    assert _move(connection, match=[("id = ?", "a")]) == []
    assert _statuses(connection)["a"] == "approved"


def test_pair_outside_the_table_is_refused_before_any_write(connection) -> None:
    with pytest.raises(TransitionRefused) as refused:
        _move(connection, to_status="done")
    assert (refused.value.from_status, refused.value.to_status) == ("pending", "done")
    assert set(_statuses(connection).values()) == {"pending"}


def test_unknown_column_and_empty_sources_are_refused(connection) -> None:
    with pytest.raises(ValueError, match="unknown column"):
        _move(connection, fields={"owner": "z"})
    with pytest.raises(ValueError, match="from_statuses is empty"):
        _move(connection, from_statuses=())
    assert set(_statuses(connection).values()) == {"pending"}
