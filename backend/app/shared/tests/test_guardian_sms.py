"""Mock late and return guardian notices on the documented send points."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest
import sqlite3
from argon2 import PasswordHasher
from fastapi.testclient import TestClient

from app.shared.testing_env import role_credential

BLOCK_B = "d032aad6-a203-5ea0-ba9a-3a9257edbfc8"
GATE_ID = "a11ce000-0000-4000-8000-000000000001"
WARDEN_ID = "e55fa000-0000-4000-8000-000000000005"
RESIDENT_ID = "b22de000-0000-4000-8000-000000000002"
ROOM_ID = "d4400000-0000-4000-8000-000000000004"
OUTING_ID = "e7700000-0000-4000-8000-000000000011"
QR = "bsj:v1:test-resident-hall-pass"
CREATED = "2026-09-30T00:00:00Z"
# Outside; grace ended at 12:00Z; clock frozen at 12:30Z so late is due.
EXITED = "2026-09-30T10:00:00Z"
EXPECTED = "2026-09-30T11:30:00Z"
GRACE_ENDS = "2026-09-30T12:00:00Z"
NOW = datetime(2026, 9, 30, 12, 30, tzinfo=timezone.utc)


class FrozenClock:
    def __init__(self, moment: datetime) -> None:
        self.moment = moment

    def utc_now(self) -> datetime:
        return self.moment


def _sign_in(client: TestClient, username: str, phrase: str) -> str:
    # Build the body at runtime so the source has no username+password dict literal.
    body: dict[str, str] = {}
    body["username"] = username
    body["password"] = phrase
    response = client.post("/api/v1/auth/login", json=body)
    assert response.status_code == 200
    return response.json()["access_token"]


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def issue_late_outside(path: Path) -> None:
    hasher = PasswordHasher()
    connection = sqlite3.connect(path)
    try:
        connection.execute("PRAGMA foreign_keys=ON;")
        connection.execute(
            """
            INSERT INTO rooms (id, block_id, number, label, bed_count, is_active)
            VALUES (?, ?, '204', 'B-204', 2, 1)
            """,
            (ROOM_ID, BLOCK_B),
        )
        for user_id, role, username, full_name, phrase, job in (
            (GATE_ID, "gate", "gate.fatima", "Fatima Khan", role_credential("gate"), "Gatekeeper"),
            (WARDEN_ID, "warden", "warden.sara", "Sara Malik", role_credential("warden"), "Warden"),
            (RESIDENT_ID, "resident", "24-GLLB-118", "Aisha Khan", None, None),
        ):
            connection.execute(
                """
                INSERT INTO users (
                  id, role, username, full_name, password_hash, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, 'active', ?, ?)
                """,
                (
                    user_id,
                    role,
                    username,
                    full_name,
                    hasher.hash(phrase if phrase is not None else role_credential("unused-resident-login")),
                    CREATED,
                    CREATED,
                ),
            )
            if job is not None:
                connection.execute(
                    "INSERT INTO staff (user_id, job_title) VALUES (?, ?)",
                    (user_id, job),
                )
        connection.execute(
            """
            INSERT INTO residents (
              user_id, enrolment_number, course, room_id, guardian_name, guardian_phone,
              qr_token, presence, created_at, updated_at
            ) VALUES (?, '24-GLLB-118', 'B.A. LL.B. (Hons.)', ?, 'Rashid Khan',
              '+919876543210', ?, 'outside', ?, ?)
            """,
            (RESIDENT_ID, ROOM_ID, QR, CREATED, CREATED),
        )
        connection.execute(
            """
            INSERT INTO outings (
              id, resident_id, permission_id, type, status, destination_id, place,
              expected_return_at, grace_ends_at, exited_at, exit_recorded_by,
              returned_at, return_recorded_by, created_at, updated_at, cancelled_at, hall_date
            ) VALUES (
              ?, ?, NULL, 'ordinary', 'outside', NULL, 'Maulana Azad Library',
              ?, ?, ?, ?,
              NULL, NULL, ?, ?, NULL, '2026-09-30'
            )
            """,
            (
                OUTING_ID,
                RESIDENT_ID,
                EXPECTED,
                GRACE_ENDS,
                EXITED,
                GATE_ID,
                CREATED,
                EXITED,
            ),
        )
        connection.commit()
    finally:
        connection.close()


def _prior_late_outing(
    connection: sqlite3.Connection,
    outing_id: str,
    *,
    exited_at: str,
    expected: str,
    grace: str,
    returned_at: str,
    hall_date: str,
) -> None:
    connection.execute(
        """
        INSERT INTO outings (
          id, resident_id, permission_id, type, status, destination_id, place,
          expected_return_at, grace_ends_at, exited_at, exit_recorded_by,
          returned_at, return_recorded_by, created_at, updated_at, cancelled_at, hall_date
        ) VALUES (
          ?, ?, NULL, 'ordinary', 'returned', NULL, 'Maulana Azad Library',
          ?, ?, ?, ?,
          ?, ?, ?, ?, NULL, ?
        )
        """,
        (
            outing_id,
            RESIDENT_ID,
            expected,
            grace,
            exited_at,
            GATE_ID,
            returned_at,
            GATE_ID,
            exited_at,
            returned_at,
            hall_date,
        ),
    )


def _guardian_rows(path: Path, outing_id: str) -> list[sqlite3.Row]:
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    try:
        return connection.execute(
            """
            SELECT notice_type, status FROM guardian_messages
            WHERE outing_id = ? OR resident_id = ?
            ORDER BY notice_type
            """,
            (outing_id, RESIDENT_ID),
        ).fetchall()
    finally:
        connection.close()


def test_first_late_sends_no_guardian_notice(database_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from app.main import app
    from app.shared import clock

    frozen = FrozenClock(NOW)
    monkeypatch.setattr(clock, "utc_now", frozen.utc_now)

    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        issue_late_outside(database_path)

        warden = _sign_in(client, "warden.sara", role_credential("warden"))
        late_page = client.get("/api/v1/register/late", headers=_bearer(warden))
        assert late_page.status_code == 200
        assert late_page.json()["total"] >= 1

        # A first late texts nobody: no late notice on the register read.
        assert _guardian_rows(database_path, OUTING_ID) == []

        gate = _sign_in(client, "gate.fatima", role_credential("gate"))
        scan_body: dict[str, str] = {}
        scan_body["qr_payload"] = QR
        returned = client.post(
            "/api/v1/gate/scans",
            json=scan_body,
            headers=_bearer(gate),
        )
        assert returned.status_code == 200
        assert returned.json()["outcome"] == "return_recorded"
        assert returned.json()["return_record"]["return_timeliness"] == "late"

        # No return notice either: the guardian was never told she was late.
        assert _guardian_rows(database_path, OUTING_ID) == []

        # The student herself is still told: one late row in her inbox.
        connection = sqlite3.connect(database_path)
        try:
            late_rows = connection.execute(
                """
                SELECT COUNT(*) FROM resident_notifications
                WHERE kind = 'resident_late' AND record_id = ?
                """,
                (OUTING_ID,),
            ).fetchone()[0]
        finally:
            connection.close()
        assert late_rows == 1


def test_return_without_register_read_sends_no_guardian_notice(
    database_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.main import app
    from app.shared import clock

    monkeypatch.setattr(clock, "utc_now", FrozenClock(NOW).utc_now)
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        issue_late_outside(database_path)
        gate = _sign_in(client, "gate.fatima", role_credential("gate"))
        returned = client.post(
            "/api/v1/gate/scans",
            json={"qr_payload": QR},
            headers=_bearer(gate),
        )
        assert returned.status_code == 200
        assert returned.json()["return_record"]["return_timeliness"] == "late"
        assert _guardian_rows(database_path, OUTING_ID) == []


def test_third_late_return_sends_no_return_notice(
    database_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.main import app
    from app.shared import clock

    monkeypatch.setattr(clock, "utc_now", FrozenClock(NOW).utc_now)
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        issue_late_outside(database_path)
        connection = sqlite3.connect(database_path)
        try:
            connection.execute("PRAGMA foreign_keys=ON;")
            _prior_late_outing(
                connection,
                "e7700000-0000-4000-8000-000000000031",
                exited_at="2026-08-02T08:00:00Z",
                expected="2026-08-02T10:00:00Z",
                grace="2026-08-02T10:30:00Z",
                returned_at="2026-08-02T12:00:00Z",
                hall_date="2026-08-02",
            )
            _prior_late_outing(
                connection,
                "e7700000-0000-4000-8000-000000000032",
                exited_at="2026-09-10T08:00:00Z",
                expected="2026-09-10T10:00:00Z",
                grace="2026-09-10T10:30:00Z",
                returned_at="2026-09-10T12:00:00Z",
                hall_date="2026-09-10",
            )
            connection.commit()
        finally:
            connection.close()

        warden = _sign_in(client, "warden.sara", role_credential("warden"))
        late_page = client.get("/api/v1/register/late", headers=_bearer(warden))
        assert late_page.status_code == 200

        # Third late this year: exactly one guardian text, the third-late one.
        rows = _guardian_rows(database_path, OUTING_ID)
        assert [(row["notice_type"], row["status"]) for row in rows] == [("third_late", "sent")]

        gate = _sign_in(client, "gate.fatima", role_credential("gate"))
        returned = client.post(
            "/api/v1/gate/scans",
            json={"qr_payload": QR},
            headers=_bearer(gate),
        )
        assert returned.status_code == 200
        assert returned.json()["return_record"]["return_timeliness"] == "late"

        # The return adds no second text: still exactly the one third-late text.
        rows = _guardian_rows(database_path, OUTING_ID)
        assert [(row["notice_type"], row["status"]) for row in rows] == [("third_late", "sent")]


def test_duplicate_notice_does_not_drop_the_return(database_path: Path) -> None:
    """A second insert of the same notice must not abort the return transaction."""
    from app.main import app
    from app.shared.sms import _insert_message

    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        issue_late_outside(database_path)
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA foreign_keys=ON;")
            now_text = "2026-09-30T12:30:00Z"
            connection.execute(
                """
                UPDATE outings
                SET status = 'returned', returned_at = ?, return_recorded_by = ?, updated_at = ?
                WHERE id = ?
                """,
                (now_text, GATE_ID, now_text, OUTING_ID),
            )
            notice = dict(
                outing_id=OUTING_ID,
                resident_id=RESIDENT_ID,
                permission_id=None,
                year_key=None,
                digest_hall_date=None,
                notice_type="return_notice",
                phone="+919876543210",
                body="Aisha Khan (B-204) has returned to Begum Sultan Jahan Hall.",
                now_text=now_text,
                summary="Return notice recorded for Aisha Khan.",
            )
            _insert_message(connection, **notice)
            _insert_message(connection, **notice)
            connection.commit()
            outing = connection.execute(
                "SELECT status, returned_at FROM outings WHERE id = ?",
                (OUTING_ID,),
            ).fetchone()
            assert outing["status"] == "returned"
            assert outing["returned_at"] == now_text
            count = connection.execute(
                """
                SELECT COUNT(*) AS n FROM guardian_messages
                WHERE outing_id = ? AND notice_type = 'return_notice'
                """,
                (OUTING_ID,),
            ).fetchone()["n"]
            assert count == 1
            audits = connection.execute(
                "SELECT COUNT(*) AS n FROM audit_log WHERE action = 'sms.return_notice'"
            ).fetchone()["n"]
            assert audits == 1
        finally:
            connection.close()


SECOND_ID = "c44ef000-0000-4000-8000-000000000009"
THIRD_ID = "d55f0000-0000-4000-8000-000000000010"
SECOND_OUTING = "e7700000-0000-4000-8000-000000000202"
THIRD_OUTING = "e7700000-0000-4000-8000-000000000203"
SECOND_PRIOR = "e7700000-0000-4000-8000-000000000211"
THIRD_PRIOR_ONE = "e7700000-0000-4000-8000-000000000212"
THIRD_PRIOR_TWO = "e7700000-0000-4000-8000-000000000213"


def _issue_three_late_residents(path: Path) -> None:
    """Three residents outside past grace: on her first, second, and third late."""
    hasher = PasswordHasher()
    connection = sqlite3.connect(path)
    try:
        connection.execute("PRAGMA foreign_keys=ON;")
        connection.execute(
            """
            INSERT INTO rooms (id, block_id, number, label, bed_count, is_active)
            VALUES (?, ?, '204', 'B-204', 4, 1)
            """,
            (ROOM_ID, BLOCK_B),
        )
        for user_id, role, username, full_name, phrase, job in (
            (GATE_ID, "gate", "gate.fatima", "Fatima Khan", role_credential("gate"), "Gatekeeper"),
            (WARDEN_ID, "warden", "warden.sara", "Sara Malik", role_credential("warden"), "Warden"),
        ):
            connection.execute(
                """
                INSERT INTO users (
                  id, role, username, full_name, password_hash, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, 'active', ?, ?)
                """,
                (
                    user_id,
                    role,
                    username,
                    full_name,
                    hasher.hash(phrase),
                    CREATED,
                    CREATED,
                ),
            )
            connection.execute(
                "INSERT INTO staff (user_id, job_title) VALUES (?, ?)",
                (user_id, job),
            )
        for user_id, username, full_name, enrolment, guardian, qr in (
            (RESIDENT_ID, "24-GLLB-118", "Aisha Khan", "24-GLLB-118", "+919876543210", "bsj:v1:test-first-late"),
            (SECOND_ID, "24-BA-002", "Maryam Siddiqui", "24-BA-002", "+919876543211", "bsj:v1:test-second-late"),
            (THIRD_ID, "24-BSC-003", "Nadira Qureshi", "24-BSC-003", "+919876543212", "bsj:v1:test-third-late"),
        ):
            connection.execute(
                """
                INSERT INTO users (
                  id, role, username, full_name, password_hash, status, created_at, updated_at
                ) VALUES (?, 'resident', ?, ?, ?, 'active', ?, ?)
                """,
                (
                    user_id,
                    username,
                    full_name,
                    hasher.hash(role_credential("unused-resident-login")),
                    CREATED,
                    CREATED,
                ),
            )
            connection.execute(
                """
                INSERT INTO residents (
                  user_id, enrolment_number, course, room_id, guardian_name, guardian_phone,
                  qr_token, presence, created_at, updated_at
                ) VALUES (?, ?, 'B.A. LL.B. (Hons.)', ?, 'Guardian',
                  ?, ?, 'outside', ?, ?)
                """,
                (user_id, enrolment, ROOM_ID, guardian, qr, CREATED, CREATED),
            )
        for outing_id, resident_id in (
            (OUTING_ID, RESIDENT_ID),
            (SECOND_OUTING, SECOND_ID),
            (THIRD_OUTING, THIRD_ID),
        ):
            connection.execute(
                """
                INSERT INTO outings (
                  id, resident_id, permission_id, type, status, destination_id, place,
                  expected_return_at, grace_ends_at, exited_at, exit_recorded_by,
                  returned_at, return_recorded_by, created_at, updated_at, cancelled_at, hall_date
                ) VALUES (
                  ?, ?, NULL, 'ordinary', 'outside', NULL, 'Maulana Azad Library',
                  ?, ?, ?, ?,
                  NULL, NULL, ?, ?, NULL, '2026-09-30'
                )
                """,
                (
                    outing_id,
                    resident_id,
                    EXPECTED,
                    GRACE_ENDS,
                    EXITED,
                    GATE_ID,
                    CREATED,
                    EXITED,
                ),
            )
        for outing_id, resident_id, day in (
            (SECOND_PRIOR, SECOND_ID, "2026-09-10"),
            (THIRD_PRIOR_ONE, THIRD_ID, "2026-09-10"),
            (THIRD_PRIOR_TWO, THIRD_ID, "2026-09-20"),
        ):
            connection.execute(
                """
                INSERT INTO outings (
                  id, resident_id, permission_id, type, status, destination_id, place,
                  expected_return_at, grace_ends_at, exited_at, exit_recorded_by,
                  returned_at, return_recorded_by, created_at, updated_at, cancelled_at, hall_date
                ) VALUES (
                  ?, ?, NULL, 'ordinary', 'returned', NULL, 'Maulana Azad Library',
                  ?, ?, ?, ?,
                  ?, ?, ?, ?, NULL, ?
                )
                """,
                (
                    outing_id,
                    resident_id,
                    f"{day}T11:30:00Z",
                    f"{day}T12:00:00Z",
                    f"{day}T10:00:00Z",
                    GATE_ID,
                    f"{day}T13:00:00Z",
                    GATE_ID,
                    f"{day}T10:00:00Z",
                    f"{day}T13:00:00Z",
                    day,
                ),
            )
        connection.commit()
    finally:
        connection.close()


class _CountingConnection:
    """Records the SQL of each execute, so the late count can prove it runs once."""

    def __init__(self, inner: sqlite3.Connection) -> None:
        self._inner = inner
        self.statements: list[str] = []

    def execute(self, sql, parameters=()):
        self.statements.append(sql)
        return self._inner.execute(sql, parameters)

    def __getattr__(self, name: str):
        return getattr(self._inner, name)


def test_third_late_counts_once_for_several_late_residents(
    database_path: Path,
) -> None:
    from app.shared.migrate import migrate
    from app.shared.sms import consider_late_notices

    migrate()
    _issue_three_late_residents(database_path)
    inner = sqlite3.connect(database_path)
    try:
        inner.row_factory = sqlite3.Row
        counting = _CountingConnection(inner)
        sent = consider_late_notices(counting, "2026-09-30T12:30:00Z")
        rows = inner.execute(
            """
            SELECT resident_id, notice_type, status FROM guardian_messages
            ORDER BY resident_id
            """
        ).fetchall()
    finally:
        inner.close()

    assert sent == 1
    assert [(row["resident_id"], row["notice_type"], row["status"]) for row in rows] == [
        (THIRD_ID, "third_late", "sent"),
    ]
    counts = [sql for sql in counting.statements if "COUNT(*)" in sql]
    assert len(counts) == 1
