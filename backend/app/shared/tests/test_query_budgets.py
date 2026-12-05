"""A query budget per endpoint, so a slow pattern cannot land again.

The hall was slow because a request ran one database query per row, loaded
a whole table to filter it in Python, or read the same rows twice. Each of
those is one HTTPS round trip to Turso on live, so a request that runs 14
queries waits about 14 round trips. This file is the guard: every endpoint
that reads a list has a budget, and a test fails when a change pushes a
request over it.

The guard has two parts. The count catches one query per row and the same
rows read twice. The SQL text catches loading everything and filtering in
Python, and reading without a LIMIT, because those are still one query:
the test asserts the LIMIT is in the SQL, not in Python.

The counts come from the request itself. ``query_log`` records every SQL
statement the hall runs through a test connection. A test resets the log
just before the call it measures, then reads what the call ran. PRAGMA
statements are connection setup and are left out.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.shared.testing_env import role_credential


BLOCK_A = "01b885ad-e40d-56a4-81ab-2371f654f558"
BLOCK_B = "d032aad6-a203-5ea0-ba9a-3a9257edbfc8"
GATE_ID = "a11ce000-0000-4000-8000-000000000001"
WARDEN_ID = "e55fa000-0000-4000-8000-000000000005"
RESIDENT_ID = "b22de000-0000-4000-8000-000000000002"
OTHER_ID = "c44ef000-0000-4000-8000-000000000009"
ROOM_B204 = "d4400000-0000-4000-8000-000000000004"
ROOM_A101 = "d4400000-0000-4000-8000-000000000006"
ROOM_A102 = "d4400000-0000-4000-8000-000000000007"
ROOM_A103 = "d4400000-0000-4000-8000-000000000008"
CREATED = "2026-09-30T00:00:00Z"
NOW = "2026-09-30T13:00:00Z"

# A request that reads a list may run this many statements. The number is
# the fixed code plus a little room for the auth and identity checks that
# every signed-in request pays. If a change needs more, the budget moves
# only with a reason in the commit, never silently.
HOME_BUDGET = 10
REGISTER_SUMMARY_BUDGET = 16
HISTORY_BUDGET = 8


class FrozenClock:
    def utc_now(self) -> datetime:
        return datetime(2026, 9, 30, 13, 0, tzinfo=timezone.utc)


def sign_in(client: TestClient, username: str, password: str) -> str:
    response = client.post(
        "/api/v1/auth/login", json={"username": username, "password": password}
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def seed_hall(path: Path) -> None:
    """One gate user, one warden, two residents in two blocks, one open outing."""
    from app.shared.auth.security import hash_password

    connection = sqlite3.connect(path)
    try:
        connection.execute("PRAGMA foreign_keys=ON;")
        for room_id, block_id, number, label in (
            (ROOM_B204, BLOCK_B, "204", "B-204"),
            (ROOM_A101, BLOCK_A, "101", "A-101"),
            (ROOM_A102, BLOCK_A, "102", "A-102"),
            (ROOM_A103, BLOCK_A, "103", "A-103"),
        ):
            connection.execute(
                """
                INSERT INTO rooms (id, block_id, number, label, bed_count, is_active)
                VALUES (?, ?, ?, ?, 2, 1)
                """,
                (room_id, block_id, number, label),
            )
        people = (
            (GATE_ID, "gate", "gate.fatima", "Fatima Khan", role_credential("gate")),
            (WARDEN_ID, "warden", "warden.sara", "Sara Malik", role_credential("warden")),
            (RESIDENT_ID, "resident", "24-GLLB-118", "Aisha Khan", role_credential("resident")),
            (OTHER_ID, "resident", "24-BA-002", "Maryam Siddiqui", role_credential("resident-20")),
        )
        for user_id, role, username, full_name, password in people:
            connection.execute(
                """
                INSERT INTO users (
                  id, role, username, full_name, password_hash, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, 'active', ?, ?)
                """,
                (user_id, role, username, full_name, hash_password(password), CREATED, CREATED),
            )
        connection.execute(
            "INSERT INTO staff (user_id, job_title) VALUES (?, 'Gatekeeper')", (GATE_ID,)
        )
        connection.execute(
            "INSERT INTO staff (user_id, job_title) VALUES (?, 'Warden')", (WARDEN_ID,)
        )
        for user_id, username, room_id, presence, qr_token in (
            (RESIDENT_ID, "24-GLLB-118", ROOM_B204, "outside", "bsj:v1:test-resident"),
            (OTHER_ID, "24-BA-002", ROOM_A101, "inside", "bsj:v1:test-other-resident"),
        ):
            connection.execute(
                """
                INSERT INTO residents (
                  user_id, enrolment_number, course, room_id, guardian_name, guardian_phone,
                  qr_token, presence, created_at, updated_at
                ) VALUES (?, ?, 'B.A.', ?, 'Rashid Khan', '+919876543210',
                  ?, ?, ?, ?)
                """,
                (user_id, username, room_id, qr_token, presence, CREATED, CREATED),
            )
        connection.execute(
            """
            INSERT INTO outings (
              id, resident_id, permission_id, type, status, destination_id, place,
              starts_at, expected_return_at, grace_ends_at, exited_at, exit_recorded_by,
              returned_at, return_recorded_by, created_at, updated_at, cancelled_at, hall_date
            ) VALUES (
              'e7700000-0000-4000-8000-000000000011', ?, NULL, 'ordinary', 'outside',
              NULL, 'Maulana Azad Library', '2026-09-30T08:00:00Z', '2026-09-30T12:00:00Z',
              '2026-09-30T12:30:00Z', '2026-09-30T08:00:00Z', ?, NULL, NULL,
              '2026-09-30T08:00:00Z', '2026-09-30T08:00:00Z', NULL, '2026-09-30'
            )
            """,
            (RESIDENT_ID, GATE_ID),
        )
        connection.execute(
            """
            INSERT INTO permissions (
              id, resident_id, type, status, short_place, destination_detail, address,
              reason, departure_at, expected_return_at, decided_by, decided_at,
              decision_note, created_at, updated_at
            ) VALUES (
              'f8800000-0000-4000-8000-000000000011', ?, 'late_night', 'approved',
              'Library', NULL, NULL, 'Study', '2026-09-30T20:00:00Z',
              '2026-09-30T23:00:00Z', ?, '2026-09-30T07:30:00Z', NULL,
              '2026-09-30T07:00:00Z', '2026-09-30T07:30:00Z'
            )
            """,
            (RESIDENT_ID, WARDEN_ID),
        )
        connection.commit()
    finally:
        connection.close()


# The guard itself, proved before any endpoint budget uses it.


def test_query_log_counts_each_statement(database_path: Path, query_log) -> None:
    from app.shared.migrate import migrate

    migrate()
    query_log.reset()
    connection = sqlite3.connect(database_path)
    try:
        connection.execute("SELECT 1 FROM hall_settings WHERE id = 'hall'")
        connection.execute("SELECT 1 FROM blocks")
        connection.execute("SELECT 1 FROM rooms")
    finally:
        connection.close()
    assert query_log.count == 3


def test_query_log_counts_a_query_in_a_loop(database_path: Path, query_log) -> None:
    """One query per row is visible: one for the list, then one per block."""
    from app.shared.migrate import migrate

    migrate()
    query_log.reset()
    connection = sqlite3.connect(database_path)
    try:
        block_ids = [row[0] for row in connection.execute("SELECT id FROM blocks").fetchall()]
        for block_id in block_ids:
            connection.execute(
                "SELECT COUNT(*) FROM residents "
                "JOIN rooms ON rooms.id = residents.room_id WHERE rooms.block_id = ?",
                (block_id,),
            ).fetchone()
    finally:
        connection.close()
    # One query for the block list, then one per block. That is the N+1
    # pattern, and the log must show it, or no budget can catch it.
    assert len(block_ids) >= 3
    assert query_log.count == 1 + len(block_ids)


def test_query_log_records_the_sql(database_path: Path, query_log) -> None:
    from app.shared.migrate import migrate

    migrate()
    query_log.reset()
    connection = sqlite3.connect(database_path)
    try:
        connection.execute(
            "SELECT * FROM outings WHERE resident_id = ? ORDER BY created_at DESC LIMIT 50",
            (RESIDENT_ID,),
        ).fetchall()
    finally:
        connection.close()
    assert query_log.count == 1
    assert "WHERE" in query_log.statements[0]
    assert "LIMIT" in query_log.statements[0]


def test_query_log_ignores_pragma(database_path: Path, query_log) -> None:
    from app.shared.migrate import migrate

    migrate()
    query_log.reset()
    connection = sqlite3.connect(database_path)
    try:
        connection.execute("PRAGMA foreign_keys=ON;")
        connection.execute("PRAGMA journal_mode=WAL;")
    finally:
        connection.close()
    assert query_log.count == 0


# The budgets. Each one fails when the pattern it guards comes back.


def test_home_stays_within_query_budget(
    database_path: Path, monkeypatch: pytest.MonkeyPatch, query_log
) -> None:
    """Home reads the resident's open outings once, not four times."""
    from app.shared import clock
    from app.main import app

    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    with TestClient(app) as client:
        seed_hall(database_path)
        token = sign_in(client, "24-GLLB-118", role_credential("resident"))
        query_log.reset()
        response = client.get("/api/v1/me/home", headers=auth_headers(token))
    assert response.status_code == 200
    assert query_log.count <= HOME_BUDGET, (
        f"home ran {query_log.count} queries, budget is {HOME_BUDGET}: {query_log.statements}"
    )
    # The resident's open outings are read once. The counts query and the
    # recent-history union also read outings, but they are not the open
    # outing list: the counts are COUNT(*) subqueries and the history is a
    # UNION. Before the fix the open list was four overlapping queries.
    outing_queries = [
        s
        for s in query_log.statements
        if "FROM outings" in s and "COUNT(*)" not in s and "UNION" not in s
    ]
    assert len(outing_queries) == 1, (
        f"home read the resident's outings {len(outing_queries)} times: {outing_queries}"
    )


def test_register_summary_stays_within_query_budget(
    database_path: Path, monkeypatch: pytest.MonkeyPatch, query_log
) -> None:
    """The register summary counts every block in one query, not one per block."""
    from app.shared import clock
    from app.main import app

    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    with TestClient(app) as client:
        seed_hall(database_path)
        token = sign_in(client, "warden.sara", role_credential("warden"))
        query_log.reset()
        response = client.get("/api/v1/register/summary", headers=auth_headers(token))
    assert response.status_code == 200
    assert query_log.count <= REGISTER_SUMMARY_BUDGET, (
        f"register summary ran {query_log.count} queries, "
        f"budget is {REGISTER_SUMMARY_BUDGET}: {query_log.statements}"
    )
    summary_queries = [
        s for s in query_log.statements if "FROM residents" in s and "GROUP BY" in s
    ]
    assert len(summary_queries) == 1, (
        f"register summary grouped the counts {len(summary_queries)} times: {summary_queries}"
    )


def test_history_filter_runs_in_sql(
    database_path: Path, monkeypatch: pytest.MonkeyPatch, query_log
) -> None:
    """A history list is a LIMIT in SQL, not a load-all then slice in Python."""
    from app.shared import clock
    from app.main import app

    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    with TestClient(app) as client:
        seed_hall(database_path)
        token = sign_in(client, "24-GLLB-118", role_credential("resident"))
        query_log.reset()
        response = client.get(
            "/api/v1/me/history?kind=outing&limit=50", headers=auth_headers(token)
        )
    assert response.status_code == 200
    assert query_log.count <= HISTORY_BUDGET, (
        f"history ran {query_log.count} queries, budget is {HISTORY_BUDGET}: {query_log.statements}"
    )
    # The outing list is the history query that loads the whole list. It
    # selects ordinary outings for one resident. After the fix it carries a
    # LIMIT; before the fix it loads every outing and the route slices in
    # Python. The LIMIT 1 inside the permissions subquery does not count.
    outing_list = [
        s
        for s in query_log.statements
        if "FROM outings" in s and "type = 'ordinary'" in s
    ]
    assert outing_list, f"no outing history query ran: {query_log.statements}"
    assert any("LIMIT" in s for s in outing_list), (
        f"history loaded the outing list without a LIMIT: {outing_list}"
    )


def test_third_late_counts_once_for_every_late_resident(
    database_path: Path, monkeypatch: pytest.MonkeyPatch, query_log
) -> None:
    """The third-late count is one GROUP BY, not one COUNT per late resident."""
    from app.shared import clock
    from app.main import app

    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    with TestClient(app) as client:
        seed_hall(database_path)
        connection = sqlite3.connect(database_path)
        try:
            # Two more residents, each with three late outings in this
            # academic year, so each is on her third late. The resident in
            # seed_hall is outside past grace, which is her first late.
            _seed_third_late_resident(connection, "d66ef000-0000-4000-8000-0000000000c1", "24-BA-003", "Zara Ahmed", "+919876543212", "bsj:v1:test-zara", ROOM_A102)
            _seed_third_late_resident(connection, "e66ff000-0000-4000-8000-0000000000c2", "24-BA-004", "Noor Fatima", "+919876543213", "bsj:v1:test-noor", ROOM_A103)
            connection.commit()
        finally:
            connection.close()
        warden = sign_in(client, "warden.sara", role_credential("warden"))
        query_log.reset()
        response = client.get("/api/v1/register/late", headers=auth_headers(warden))
    assert response.status_code == 200
    count_queries = [
        s for s in query_log.statements if "COUNT(*)" in s and "FROM outings" in s
    ]
    assert len(count_queries) == 1, (
        f"third-late counted late outings {len(count_queries)} times, "
        f"once per resident instead of once for all: {count_queries}"
    )
    assert "GROUP BY" in count_queries[0], (
        f"third-late count is not one GROUP BY: {count_queries[0]}"
    )


def _seed_third_late_resident(
    connection: sqlite3.Connection,
    user_id: str,
    enrolment: str,
    full_name: str,
    phone: str,
    qr_token: str,
    room_id: str,
) -> None:
    """A resident with exactly three late outings in this academic year."""
    from app.shared.auth.security import hash_password

    connection.execute(
        """
        INSERT INTO users (
          id, role, username, full_name, password_hash, status, created_at, updated_at
        ) VALUES (?, 'resident', ?, ?, ?, 'active', ?, ?)
        """,
        (user_id, enrolment, full_name, hash_password(role_credential("resident")), CREATED, CREATED),
    )
    connection.execute(
        """
        INSERT INTO residents (
          user_id, enrolment_number, course, room_id, guardian_name, guardian_phone,
          qr_token, presence, created_at, updated_at
        ) VALUES (?, ?, 'B.A.', ?, 'Rashid Khan', ?, ?, 'outside', ?, ?)
        """,
        (user_id, enrolment, room_id, phone, qr_token, CREATED, CREATED),
    )
    for index, day in enumerate(("2026-08-02", "2026-09-10", "2026-09-29")):
        # The first two are returned after grace. The third is still outside
        # past grace, so she is currently late and this is her third late.
        late_now = index == 2
        connection.execute(
            """
            INSERT INTO outings (
              id, resident_id, permission_id, type, status, destination_id, place,
              starts_at, expected_return_at, grace_ends_at, exited_at, exit_recorded_by,
              returned_at, return_recorded_by, created_at, updated_at, cancelled_at, hall_date
            ) VALUES (?, ?, NULL, 'ordinary', ?, NULL, 'Library',
              ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)
            """,
            (
                f"e7700000-0000-4000-8000-{user_id[:4]}000000{index:02d}",
                user_id,
                "outside" if late_now else "returned",
                f"{day}T08:00:00Z",
                f"{day}T10:00:00Z",
                f"{day}T10:30:00Z",
                f"{day}T08:00:00Z",
                GATE_ID,
                None if late_now else f"{day}T12:00:00Z",
                None if late_now else GATE_ID,
                f"{day}T08:00:00Z",
                f"{day}T12:00:00Z" if not late_now else f"{day}T08:00:00Z",
                day,
            ),
        )
