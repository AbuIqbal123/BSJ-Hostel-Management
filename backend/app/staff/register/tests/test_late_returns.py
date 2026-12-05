"""Warden late-returns record: current and past late returns with filters."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.shared.testing_env import role_credential
from app.staff.register.tests.staff_desk_records import (
    OUT_LATE_NOW,
    OUT_LATE_PAST,
    store_outings,
)
from app.staff.register.tests.test_permission_queue import (
    AISHA_ID,
    BLOCK_A,
    BLOCK_B,
    CREATED,
    ZARA_ID,
    FrozenClock,
    auth,
    issue_people,
    sign_in,
)

ARTIFACT = Path(__file__).resolve().parent / "artifacts" / "late-returns.json"
PATH = "/api/v1/register/late-returns"


def block_names(path: Path) -> dict[str, str]:
    connection = sqlite3.connect(path)
    try:
        return dict(connection.execute("SELECT id, name FROM blocks").fetchall())
    finally:
        connection.close()


def test_late_returns_record(database_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.shared import clock
    from app.shared.migrate import migrate

    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    migrate()

    from app.main import app

    with TestClient(app) as client:
        issue_people(database_path)
        store_outings(database_path)
        names = block_names(database_path)
        now_row = {
            "id": OUT_LATE_NOW,
            "resident_id": AISHA_ID,
            "resident_name": "Aisha Khan",
            "room_label": "B-204",
            "block_id": BLOCK_B,
            "block_name": names[BLOCK_B],
            "source": "ordinary",
            "due_at": "2026-09-30T12:00:00Z",
            "returned_at": None,
            "minutes_late": 60,
        }
        past_row = {
            "id": OUT_LATE_PAST,
            "resident_id": ZARA_ID,
            "resident_name": "Zara Ahmed",
            "room_label": "A-101",
            "block_id": BLOCK_A,
            "block_name": names[BLOCK_A],
            "source": "late_night",
            "due_at": "2026-09-29T16:00:00Z",
            "returned_at": "2026-09-29T16:45:00Z",
            "minutes_late": 45,
        }

        gate = sign_in(client, "gate.fatima", role_credential("gate"))
        assert client.get(PATH, headers=auth(gate)).status_code == 403
        warden = sign_in(client, "warden.sara", role_credential("warden"))
        provost = sign_in(client, "provost.halima", role_credential("provost"))

        def page(token: str, **params) -> dict:
            response = client.get(PATH, params=params, headers=auth(token))
            assert response.status_code == 200, response.text
            return response.json()

        expected = {
            "all": {"total": 2, "limit": 50, "offset": 0, "items": [now_row, past_row]},
            "now": {"total": 1, "limit": 50, "offset": 0, "items": [now_row]},
            "past": {"total": 1, "limit": 50, "offset": 0, "items": [past_row]},
            "late_night": {"total": 1, "limit": 50, "offset": 0, "items": [past_row]},
            "on_30th": {"total": 1, "limit": 50, "offset": 0, "items": [now_row]},
            "second_page": {"total": 2, "limit": 1, "offset": 1, "items": [past_row]},
        }
        got = {
            "all": page(warden),
            "now": page(warden, state="now"),
            "past": page(provost, state="past"),
            "late_night": page(warden, source="late_night"),
            "on_30th": page(warden, **{"from": "2026-09-30", "to": "2026-09-30"}),
            "second_page": page(warden, limit=1, offset=1),
        }
        assert got == expected

        backwards = client.get(
            PATH, params={"from": "2026-09-30", "to": "2026-09-29"}, headers=auth(warden)
        )
        assert backwards.status_code == 422
        assert backwards.json()["error"]["code"] == "validation_error"
        assert client.get(PATH, params={"source": "guest"}, headers=auth(warden)).status_code == 422

    ARTIFACT.write_text(json.dumps(expected, indent=2) + "\n", encoding="utf-8")
    assert json.loads(ARTIFACT.read_text(encoding="utf-8")) == expected


class _RecordingConnection:
    """Records the SQL and params of each execute, so a plan can be read back."""

    def __init__(self, inner: sqlite3.Connection) -> None:
        self._inner = inner
        self.calls: list[tuple[str, tuple]] = []

    def execute(self, sql, parameters=()):
        self.calls.append((sql, tuple(parameters)))
        return self._inner.execute(sql, parameters)

    def __getattr__(self, name: str):
        return getattr(self._inner, name)


def test_late_returns_drives_from_outings(
    database_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The late-returns rows come from outings, not a residents scan.

    With a hall-scale outings table the old join drove from residents and
    looked up each resident's outings. Pinning the join order to outings
    first reads the currently-late rows by the grace index.
    """
    from app.shared import clock
    from app.shared.auth.security import hash_password
    from app.shared.migrate import migrate
    from app.staff.register.records import list_late_returns

    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    migrate()
    issue_people(database_path)
    store_outings(database_path)
    connection = sqlite3.connect(database_path)
    try:
        connection.execute("PRAGMA foreign_keys=ON;")
        bulk_room = "d4400000-0000-4000-8000-000000000099"
        connection.execute(
            """
            INSERT INTO rooms (id, block_id, number, label, bed_count, is_active)
            VALUES (?, ?, '301', 'B-301', 500, 1)
            """,
            (bulk_room, BLOCK_B),
        )
        # Two hundred more residents, twenty-five cancelled outings each,
        # so the outings table is hall-scale and the rows are spread across
        # residents instead of piled on one. The cancelled outings are never
        # late, so the late-returns rows are unchanged. One shared password
        # hash keeps the seed fast; these residents never sign in.
        password = hash_password(role_credential("resident"))
        users = [
            (
                f"b3000000-0000-4000-8000-{number:012d}",
                f"24-BULK-{number:03d}",
                f"Bulk Resident {number}",
                password,
            )
            for number in range(200)
        ]
        connection.executemany(
            """
            INSERT INTO users (
              id, role, username, full_name, password_hash, status, created_at, updated_at
            ) VALUES (?, 'resident', ?, ?, ?, 'active', ?, ?)
            """,
            [(uid, name, full, pw, CREATED, CREATED) for uid, name, full, pw in users],
        )
        connection.executemany(
            """
            INSERT INTO residents (
              user_id, enrolment_number, course, room_id, guardian_name, guardian_phone,
              qr_token, presence, created_at, updated_at
            ) VALUES (?, ?, 'B.A.', ?, 'Guardian', '+919876543210',
              ?, 'inside', ?, ?)
            """,
            [
                (
                    uid,
                    name,
                    bulk_room,
                    f"bsj:v1:bulk-{number}",
                    CREATED,
                    CREATED,
                )
                for number, (uid, name, _full, _pw) in enumerate(users)
            ],
        )
        connection.executemany(
            """
            INSERT INTO outings (
              id, resident_id, type, status, place,
              expected_return_at, grace_ends_at, created_at, updated_at,
              cancelled_at, hall_date
            ) VALUES (?, ?, 'ordinary', 'cancelled', 'Market',
              ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    f"0a700000-0000-4000-8000-{(1000 + number * 25 + which):012d}",
                    uid,
                    f"2026-01-{(number * 25 + which) % 28 + 1:02d}T12:00:00Z",
                    f"2026-01-{(number * 25 + which) % 28 + 1:02d}T12:30:00Z",
                    f"2026-01-{(number * 25 + which) % 28 + 1:02d}T08:00:00Z",
                    f"2026-01-{(number * 25 + which) % 28 + 1:02d}T11:00:00Z",
                    f"2026-01-{(number * 25 + which) % 28 + 1:02d}T09:00:00Z",
                    f"2026-01-{(number * 25 + which) % 28 + 1:02d}",
                )
                for number, (uid, _name, _full, _pw) in enumerate(users)
                for which in range(25)
            ],
        )
        connection.commit()
        # The planner only picks the users-driven plan it is fixing once it
        # has statistics, as a live database does. Without them the small
        # table heuristics hide the problem.
        connection.execute("ANALYZE")
    finally:
        connection.close()

    inner = sqlite3.connect(database_path)
    try:
        inner.row_factory = sqlite3.Row
        recording = _RecordingConnection(inner)
        page = list_late_returns(
            recording,
            source=None,
            state=None,
            first_day=None,
            last_day=None,
            limit=50,
            offset=0,
        )
        assert page.total == 2
        assert [item.id for item in page.items] == [OUT_LATE_NOW, OUT_LATE_PAST]

        def plan_for(state: str | None) -> str:
            list_late_returns(
                recording,
                source=None,
                state=state,
                first_day=None,
                last_day=None,
                limit=50,
                offset=0,
            )
            sql, params = [
                (sql, params)
                for sql, params in recording.calls
                if "ORDER BY" in sql
            ][-1]
            plan = inner.execute("EXPLAIN QUERY PLAN " + sql, params).fetchall()
            return " ".join(row[3] for row in plan)

        for state in (None, "now", "past"):
            details = plan_for(state)
            assert "SCAN users" not in details, details
            assert "SCAN residents" not in details, details
        assert "USING INDEX outings_grace_ends_at" in plan_for("now")
    finally:
        inner.close()
