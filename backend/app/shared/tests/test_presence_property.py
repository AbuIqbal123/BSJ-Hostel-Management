"""Property test for the presence writer that backend/formal/Presence.tla models.

The model's invariant is that a resident is outside exactly when an outing is
outside. Every gate exit, gate return and residency end reaches that state
through one compare-and-set writer, app.shared.presence.move_presence. Here
hypothesis drives random, stale and repeated moves (two gate phones racing,
a replayed scan) against a real migrated SQLite database and checks the
writer never leaves a value outside {inside, outside}, moves the row only
when its from value matches, and agrees with a one-variable model.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from app.shared.auth.security import hash_password
from app.shared.migrate import migrate
from app.shared.presence import PresenceRefused, move_presence
from app.shared.testing_env import fixture_password

USER_ID = "a11ce000-0000-4000-8000-0000000000aa"
VALUES = ("inside", "outside", "away", "")
MOVES = st.lists(st.tuples(st.sampled_from(VALUES), st.sampled_from(VALUES)), max_size=25)


@pytest.fixture
def connection(database_path: Path):
    migrate()
    conn = sqlite3.connect(database_path)
    conn.row_factory = sqlite3.Row
    room_id = conn.execute("SELECT id FROM rooms WHERE is_active = 1 LIMIT 1").fetchone()["id"]
    when = "2026-12-15T00:00:00Z"
    conn.execute(
        """
        INSERT INTO users (id, role, username, full_name, password_hash, status, created_at, updated_at)
        VALUES (?, 'resident', '24-GLLB-0AA', 'Presence property', ?, 'active', ?, ?)
        """,
        (USER_ID, hash_password(fixture_password("presence-property")), when, when),
    )
    conn.execute(
        """
        INSERT INTO residents (
          user_id, enrolment_number, course, room_id, guardian_name, guardian_phone,
          qr_token, presence, created_at, updated_at
        ) VALUES (?, '24-GLLB-0AA', NULL, ?, 'G', '+919876543210', 'bsj:v1:presence-property', 'inside', ?, ?)
        """,
        (USER_ID, room_id, when, when),
    )
    conn.commit()
    yield conn
    conn.close()


# The fixture is created once per test; each example resets the one row first,
# so examples do not share state.
@settings(max_examples=200, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(moves=MOVES)
def test_presence_writer_matches_the_model(connection: sqlite3.Connection, moves: list[tuple[str, str]]) -> None:
    connection.execute("UPDATE residents SET presence = 'inside' WHERE user_id = ?", (USER_ID,))
    model = "inside"
    for step, (from_presence, to_presence) in enumerate(moves):
        allowed = {from_presence, to_presence} <= {"inside", "outside"}
        if not allowed:
            with pytest.raises(PresenceRefused):
                move_presence(connection, user_id=USER_ID, from_presence=from_presence,
                              to_presence=to_presence, updated_at=f"2026-12-15T00:00:{step:02d}Z")
        else:
            moved = move_presence(connection, user_id=USER_ID, from_presence=from_presence,
                                  to_presence=to_presence, updated_at=f"2026-12-15T00:00:{step:02d}Z")
            assert len(moved) == (1 if from_presence == model else 0)
            if moved:
                model = to_presence
        row = connection.execute("SELECT presence FROM residents WHERE user_id = ?", (USER_ID,)).fetchone()
        assert row["presence"] == model
        assert row["presence"] in {"inside", "outside"}
