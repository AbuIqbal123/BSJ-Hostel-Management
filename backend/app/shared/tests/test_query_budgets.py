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
HOME_BUDGET = 6
REGISTER_SUMMARY_BUDGET = 8
HISTORY_BUDGET = 6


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


def test_gate_activity_budget(
    database_path: Path, monkeypatch: pytest.MonkeyPatch, query_log
) -> None:
    """Gate activity runs 1 CTE query (with auth) and prunes unused branches."""
    from app.main import app
    from app.shared import clock

    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    with TestClient(app) as client:
        seed_hall(database_path)
        gate = sign_in(client, "gate.fatima", role_credential("gate"))
        query_log.reset()
        r_all = client.get("/api/v1/gate/activity", headers=auth_headers(gate))
        all_count = query_log.count

        query_log.reset()
        r_exit = client.get("/api/v1/gate/activity?event=exit", headers=auth_headers(gate))
        exit_count = query_log.count
        exit_sql = "\n".join(query_log.statements)

    assert r_all.status_code == 200
    assert r_exit.status_code == 200
    assert all_count <= 4, f"gate activity (all) ran {all_count} queries: {query_log.statements}"
    assert exit_count <= 4, f"gate activity (exit) ran {exit_count} queries"
    assert "guest_stays" not in exit_sql


def test_register_notifications_budget(
    database_path: Path, monkeypatch: pytest.MonkeyPatch, query_log
) -> None:
    """Register notifications list and mark-all-read stay within tight query budgets."""
    from app.main import app
    from app.shared import clock

    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    with TestClient(app) as client:
        seed_hall(database_path)
        warden = sign_in(client, "warden.sara", role_credential("warden"))
        query_log.reset()
        r_list = client.get("/api/v1/register/notifications", headers=auth_headers(warden))
        list_count = query_log.count

        query_log.reset()
        r_read = client.post(
            "/api/v1/register/notifications/read", json={}, headers=auth_headers(warden)
        )
        read_count = query_log.count

    assert r_list.status_code == 200
    assert r_read.status_code == 200
    assert r_read.json()["unread_count"] == 0
    assert list_count <= 4, f"register notifications ran {list_count} queries"
    assert read_count <= 4, f"register mark-all-read ran {read_count} queries"


def test_gate_scans_budget(
    database_path: Path, monkeypatch: pytest.MonkeyPatch, query_log
) -> None:
    """Gate exit and return scans reuse one scan context instead of repeating lookups."""
    from app.main import app
    from app.shared import clock

    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    with TestClient(app) as client:
        seed_hall(database_path)
        connection = sqlite3.connect(database_path)
        try:
            connection.execute(
                """
                INSERT INTO outings (
                  id, resident_id, permission_id, type, status, destination_id, place,
                  starts_at, expected_return_at, grace_ends_at, exited_at, exit_recorded_by,
                  returned_at, return_recorded_by, created_at, updated_at, cancelled_at, hall_date
                ) VALUES (
                  'e7700000-0000-4000-8000-000000000099', ?, NULL, 'ordinary', 'planned',
                  NULL, 'Campus Gate', '2026-09-30T12:45:00Z', '2026-09-30T14:00:00Z',
                  '2026-09-30T14:30:00Z', NULL, NULL, NULL, NULL,
                  '2026-09-30T08:00:00Z', '2026-09-30T08:00:00Z', NULL, '2026-09-30'
                )
                """,
                (OTHER_ID,),
            )
            connection.commit()
        finally:
            connection.close()
        gate = sign_in(client, "gate.fatima", role_credential("gate"))

        query_log.reset()
        r_exit = client.post(
            "/api/v1/gate/scans",
            json={"qr_payload": "bsj:v1:test-other-resident"},
            headers=auth_headers(gate),
        )
        exit_count = query_log.count
        exit_stmts = list(query_log.statements)

        query_log.reset()
        r_return = client.post(
            "/api/v1/gate/scans",
            json={"qr_payload": "bsj:v1:test-resident"},
            headers=auth_headers(gate),
        )
        return_count = query_log.count
        return_stmts = list(query_log.statements)

    assert r_exit.status_code == 200
    assert r_return.status_code == 200
    assert exit_count <= 10, f"gate exit ran {exit_count} queries: {exit_stmts}"
    assert return_count <= 14, f"gate late return ran {return_count} queries: {return_stmts}"


def test_guest_identity_document_budget(
    database_path: Path, monkeypatch: pytest.MonkeyPatch, query_log
) -> None:
    """Staff read of guest stay identity metadata runs in at most 2 queries (auth + 1 join)."""
    from app.main import app
    from app.shared import clock

    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    stay_id = "aa110000-0000-4000-8000-000000000001"
    with TestClient(app) as client:
        seed_hall(database_path)
        connection = sqlite3.connect(database_path)
        try:
            connection.execute(
                """
                INSERT INTO guest_stays (
                  id, host_resident_id, guest_name, relation, guest_start_date, guest_end_date,
                  reason, status, payment_status, created_at, updated_at,
                  guest_identity_kind, guest_identity_note, guest_identity_original_name,
                  guest_identity_content_type, guest_identity_uploaded_at, guest_identity_uploaded_by
                ) VALUES (
                  ?, ?, 'Sana Khan', 'Sister', '2026-10-05', '2026-10-06',
                  'Visit', 'pending', 'unpaid', ?, ?,
                  'aadhaar', NULL, 'id.png', 'image/png', ?, ?
                )
                """,
                (stay_id, RESIDENT_ID, CREATED, CREATED, CREATED, RESIDENT_ID),
            )
            connection.commit()
        finally:
            connection.close()
        warden = sign_in(client, "warden.sara", role_credential("warden"))
        query_log.reset()
        response = client.get(
            f"/api/v1/guest-stays/{stay_id}/identity-document",
            headers=auth_headers(warden),
        )
        stmts = list(query_log.statements)
        count = query_log.count

    assert response.status_code == 200
    assert count <= 2, f"guest identity read ran {count} queries: {stmts}"


def test_batch_offboard_is_o1_queries(
    database_path: Path, monkeypatch: pytest.MonkeyPatch, query_log
) -> None:
    """Offboarding N residents runs O(1) SQL queries instead of N * per-resident queries."""
    from app.main import app
    from app.shared import clock
    from app.shared.auth.security import hash_password

    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    provost_id = "f66ab000-0000-4000-8000-000000000006"
    resident_ids = [
        f"b22de000-0000-4000-8000-0000000001{i:02d}" for i in range(5)
    ]
    with TestClient(app) as client:
        seed_hall(database_path)
        connection = sqlite3.connect(database_path)
        try:
            connection.execute(
                """
                INSERT INTO users (
                  id, role, username, full_name, password_hash, status, created_at, updated_at
                ) VALUES (?, 'provost', 'provost.nadia', 'Nadia Siddiqui', ?, 'active', ?, ?)
                """,
                (provost_id, hash_password(role_credential("provost")), CREATED, CREATED),
            )
            connection.execute(
                "INSERT INTO staff (user_id, job_title) VALUES (?, 'Provost')",
                (provost_id,),
            )
            pw_hash = hash_password(role_credential("resident"))
            batch_room = "d4400000-0000-4000-8000-000000000099"
            connection.execute(
                """
                INSERT INTO rooms (id, block_id, number, label, bed_count, is_active)
                VALUES (?, ?, '199', 'A-199', 6, 1)
                """,
                (batch_room, BLOCK_A),
            )
            for i, rid in enumerate(resident_ids):
                connection.execute(
                    """
                    INSERT INTO users (
                      id, role, username, full_name, password_hash, status, created_at, updated_at
                    ) VALUES (?, 'resident', ?, ?, ?, 'active', ?, ?)
                    """,
                    (rid, f"24-BA-1{i:02d}", f"Resident {i}", pw_hash, CREATED, CREATED),
                )
                connection.execute(
                    """
                    INSERT INTO residents (
                      user_id, enrolment_number, course, room_id, guardian_name, guardian_phone,
                      qr_token, presence, created_at, updated_at
                    ) VALUES (?, ?, 'B.A.', ?, 'Guardian', '+919876543210', ?, 'inside', ?, ?)
                    """,
                    (rid, f"24-BA-1{i:02d}", batch_room, f"bsj:v1:batch-{i}", CREATED, CREATED),
                )
            connection.commit()
        finally:
            connection.close()

        provost = sign_in(client, "provost.nadia", role_credential("provost"))
        query_log.reset()
        response = client.post(
            "/api/v1/admin/residents/offboard",
            json={"resident_ids": resident_ids},
            headers=auth_headers(provost),
        )
        stmts = list(query_log.statements)
        count = query_log.count

    assert response.status_code == 200
    assert all(item["outcome"] == "ok" for item in response.json()["results"])
    assert count <= 22, f"batch offboard of 5 residents ran {count} queries: {stmts}"


def test_purge_guest_evidence_blobs_is_o1_queries(database_path: Path, query_log) -> None:
    """Purging N expired stays uses chunked IN deletes, not 2N row deletes."""
    from app.shared.late_notices import purge_guest_evidence_blobs
    from app.shared.migrate import migrate

    migrate()
    seed_hall(database_path)
    connection = sqlite3.connect(database_path)
    try:
        for i in range(5):
            stay_id = f"aa110000-0000-4000-8000-0000000002{i:02d}"
            connection.execute(
                """
                INSERT INTO guest_stays (
                  id, host_resident_id, guest_name, relation, guest_start_date, guest_end_date,
                  reason, status, payment_status, payment_marked_by, payment_marked_at,
                  decided_by, decided_at, created_at, updated_at, departed_at, departed_recorded_by,
                  arrived_at, arrived_recorded_by
                ) VALUES (
                  ?, ?, ?, 'Sister', '2026-07-01', '2026-07-02',
                  'Visit', 'departed', 'paid', ?, '2026-06-26T00:00:00Z',
                  ?, '2026-06-26T00:00:00Z', '2026-06-25T00:00:00Z', '2026-07-02T12:00:00Z',
                  '2026-07-02T12:00:00Z', ?, '2026-07-01T08:00:00Z', ?
                )
                """,
                (stay_id, RESIDENT_ID, f"Guest {i}", WARDEN_ID, WARDEN_ID, GATE_ID, GATE_ID),
            )
            connection.execute(
                "INSERT INTO guest_stay_payment_evidence (guest_stay_id, content, size_bytes) VALUES (?, ?, 4)",
                (stay_id, b"\x89PNG"),
            )
        connection.commit()

        query_log.reset()
        result = purge_guest_evidence_blobs(
            connection, now_text="2026-09-30T13:00:00Z", retention_days=30
        )
        stmts = list(query_log.statements)
        count = query_log.count
    finally:
        connection.close()

    assert result == {"stays": 5, "identity_blobs": 5, "payment_blobs": 5}
    assert count <= 4, f"purge ran {count} queries: {stmts}"


def test_resident_notifications_needs_action_isolated(
    database_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """filter=needs_action must not leak another resident's pending roommate requests."""
    from app.main import app
    from app.shared import clock

    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    with TestClient(app) as client:
        seed_hall(database_path)
        connection = sqlite3.connect(database_path)
        try:
            stay_id = "aa110000-0000-4000-8000-000000000301"
            connection.execute(
                """
                INSERT INTO guest_stays (
                  id, host_resident_id, guest_name, relation, guest_start_date, guest_end_date,
                  reason, status, payment_status, created_at, updated_at,
                  guest_identity_uploaded_at
                ) VALUES (
                  ?, ?, 'Foreign Guest', 'Cousin', '2026-10-05', '2026-10-06',
                  'Visit', 'pending', 'unpaid', '2026-09-30T10:00:00Z', '2026-09-30T10:00:00Z',
                  '2026-09-30T10:05:00Z'
                )
                """,
                (stay_id, RESIDENT_ID),
            )
            connection.execute(
                """
                INSERT INTO resident_notifications (
                  id, resident_id, kind, record_id, actor_user_id, decision, created_at
                ) VALUES (
                  'bb110000-0000-4000-8000-000000000301', ?,
                  'guest_stay_roommate_requested', ?, '', NULL, '2026-09-30T10:05:00Z'
                )
                """,
                (OTHER_ID, stay_id),
            )
            connection.commit()
        finally:
            connection.close()

        aisha = sign_in(client, "24-GLLB-118", role_credential("resident"))
        response = client.get(
            "/api/v1/me/notifications?filter=needs_action",
            headers=auth_headers(aisha),
        )
    assert response.status_code == 200
    assert response.json()["items"] == []


def test_hot_queries_use_indexes_after_analyze() -> None:
    """Confirm hot list/count queries avoid full table scans once ANALYZE has run."""
    from app.residents.home.records import history_items
    from app.shared.auth.security import hash_password
    from app.shared.migrate import _BOOKKEEPING, MIGRATIONS, _apply
    from app.staff.gate.records import list_gate_activity
    from app.staff.office.audit_records import list_audit_rows
    from app.staff.register.records import list_events, list_late_returns, unread_count

    captured: list[tuple[str, str]] = []

    class RecordingConnection:
        def __init__(self, inner: sqlite3.Connection) -> None:
            self._inner = inner

        def execute(self, sql: str, params=()):
            stripped = " ".join(sql.split())
            if stripped.lstrip().upper().startswith(("SELECT", "WITH")):
                plan = "\n".join(
                    row["detail"]
                    for row in self._inner.execute(f"EXPLAIN QUERY PLAN {sql}", params).fetchall()
                )
                captured.append((stripped, plan))
            return self._inner.execute(sql, params)

    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    try:
        connection.execute(_BOOKKEEPING)
        connection.execute("PRAGMA foreign_keys=OFF")
        for path in MIGRATIONS:
            _apply(connection, path)
        connection.execute("PRAGMA foreign_keys=ON")

        pw_hash = hash_password(role_credential("resident"))
        connection.execute(
            "INSERT INTO users (id, role, username, full_name, password_hash, status, created_at, updated_at) "
            "VALUES (?, 'gate', 'g1', 'Gate 1', ?, 'active', ?, ?)",
            (GATE_ID, pw_hash, CREATED, CREATED),
        )
        connection.execute("INSERT INTO staff (user_id, job_title) VALUES (?, 'Gatekeeper')", (GATE_ID,))
        connection.execute(
            "INSERT INTO users (id, role, username, full_name, password_hash, status, created_at, updated_at) "
            "VALUES (?, 'warden', 'w1', 'Warden 1', ?, 'active', ?, ?)",
            (WARDEN_ID, pw_hash, CREATED, CREATED),
        )
        connection.execute("INSERT INTO staff (user_id, job_title) VALUES (?, 'Warden')", (WARDEN_ID,))
        connection.execute(
            "INSERT INTO rooms (id, block_id, number, label, bed_count, is_active) VALUES (?, ?, '101', 'A-101', 12, 1)",
            (ROOM_A101, BLOCK_A),
        )
        sample_residents = [RESIDENT_ID] + [
            f"b22de000-0000-4000-8000-1000000000{i:02d}" for i in range(9)
        ]
        for idx, rid in enumerate(sample_residents):
            connection.execute(
                "INSERT INTO users (id, role, username, full_name, password_hash, status, created_at, updated_at) "
                "VALUES (?, 'resident', ?, ?, ?, 'active', ?, ?)",
                (rid, f"r-{idx}", f"Resident {idx}", pw_hash, CREATED, CREATED),
            )
            connection.execute(
                "INSERT INTO residents (user_id, enrolment_number, course, room_id, guardian_name, guardian_phone, qr_token, presence, created_at, updated_at) "
                "VALUES (?, ?, 'BA', ?, 'G', '+919876543210', ?, 'inside', ?, ?)",
                (rid, f"r-{idx}", ROOM_A101, f"bsj:v1:r-{idx}", CREATED, CREATED),
            )
        connection.executemany(
            "INSERT INTO outings (id, resident_id, permission_id, type, status, destination_id, place, starts_at, expected_return_at, grace_ends_at, exited_at, exit_recorded_by, returned_at, return_recorded_by, created_at, updated_at, cancelled_at, hall_date) "
            "VALUES (?, ?, NULL, 'ordinary', 'returned', NULL, 'Lib', ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)",
            [
                (
                    f"11111111-0000-4000-8000-{i:012x}",
                    sample_residents[i % len(sample_residents)],
                    f"2026-08-{(i % 28) + 1:02d}T08:00:00Z",
                    f"2026-08-{(i % 28) + 1:02d}T10:00:00Z",
                    f"2026-08-{(i % 28) + 1:02d}T10:30:00Z",
                    f"2026-08-{(i % 28) + 1:02d}T08:00:00Z",
                    GATE_ID,
                    f"2026-08-{(i % 28) + 1:02d}T{'11' if i % 20 == 0 else '09'}:00:00Z",
                    GATE_ID,
                    CREATED,
                    CREATED,
                    f"2026-08-{(i % 28) + 1:02d}",
                )
                for i in range(400)
            ],
        )
        connection.executemany(
            "INSERT INTO permissions (id, resident_id, type, status, short_place, destination_detail, address, reason, departure_at, expected_return_at, decided_by, decided_at, decision_note, created_at, updated_at) "
            "VALUES (?, ?, 'late_night', 'completed', 'Lib', NULL, NULL, 'Study', ?, ?, ?, ?, NULL, ?, ?)",
            [
                (
                    f"22222222-0000-4000-8000-{i:012x}",
                    sample_residents[i % len(sample_residents)],
                    f"2026-08-{(i % 28) + 1:02d}T19:00:00Z",
                    f"2026-08-{(i % 28) + 1:02d}T22:00:00Z",
                    WARDEN_ID,
                    CREATED,
                    f"2026-08-{(i % 28) + 1:02d}T12:00:00Z",
                    CREATED,
                )
                for i in range(200)
            ],
        )
        connection.executemany(
            "INSERT INTO guest_stays (id, host_resident_id, guest_name, relation, guest_start_date, guest_end_date, reason, status, payment_status, payment_marked_by, payment_marked_at, decided_by, decided_at, arrived_at, arrived_recorded_by, departed_at, departed_recorded_by, guest_identity_uploaded_at, created_at, updated_at) "
            "VALUES (?, ?, 'Guest', 'Sister', '2026-08-01', '2026-08-02', 'Visit', 'departed', 'paid', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    f"33333333-0000-4000-8000-{i:012x}",
                    sample_residents[i % len(sample_residents)],
                    WARDEN_ID,
                    CREATED,
                    WARDEN_ID,
                    CREATED,
                    f"2026-08-{(i % 28) + 1:02d}T09:00:00Z",
                    GATE_ID,
                    f"2026-08-{(i % 28) + 1:02d}T18:00:00Z",
                    GATE_ID,
                    CREATED,
                    f"2026-08-{(i % 28) + 1:02d}T08:00:00Z",
                    CREATED,
                )
                for i in range(150)
            ],
        )
        connection.executemany(
            "INSERT INTO audit_log (id, occurred_at, actor_user_id, action, entity_type, entity_id, summary) "
            "VALUES (?, ?, ?, 'resident.updated', 'resident', ?, 'Summary')",
            [
                (
                    f"44444444-0000-4000-8000-{i:012x}",
                    f"2026-08-{(i % 28) + 1:02d}T10:00:00Z",
                    WARDEN_ID,
                    sample_residents[i % len(sample_residents)],
                )
                for i in range(300)
            ],
        )
        connection.execute("ANALYZE")

        rec = RecordingConnection(connection)
        list_gate_activity(rec, event=None, from_at="2026-08-01T00:00:00Z", to_at="2026-08-31T23:59:59Z", q=None, limit=50, offset=0)
        list_gate_activity(rec, event="exit", from_at=None, to_at=None, q=None, limit=50, offset=0)
        unread_count(rec, WARDEN_ID, now_text=NOW, mark="2026-08-25T00:00:00Z")
        list_events(rec, WARDEN_ID, now_text=NOW, since="2026-08-01T00:00:00Z", filters=[], extra={}, limit=50, mark="2026-08-25T00:00:00Z")
        list_late_returns(rec, source=None, state=None, first_day=None, last_day=None, limit=50, offset=0)
        list_audit_rows(rec, q=None, entity_type=None, entity_id=None, from_day=None, to_day=None, limit=50, offset=0)
        list_audit_rows(rec, q=None, entity_type="resident", entity_id=RESIDENT_ID, from_day=None, to_day=None, limit=50, offset=0)
        history_items(rec, RESIDENT_ID, now_text=NOW, today="2026-09-30", kind="all", limit=50)
    finally:
        connection.close()

    for sql, plan in captured:
        plan_lines = [line.strip() for line in plan.splitlines()]
        for idx, line in enumerate(plan_lines):
            if "USING" in line or "PRIMARY KEY" in line:
                continue
            for table in ("outings", "permissions", "guest_stays", "audit_log"):
                if line == f"SCAN {table}" and f"CO-ROUTINE {table}" in plan_lines[:idx]:
                    continue
                assert not line.startswith(f"SCAN {table}"), (
                    f"Full table scan on {table} in:\n{sql}\nPlan:\n{plan}"
                )
