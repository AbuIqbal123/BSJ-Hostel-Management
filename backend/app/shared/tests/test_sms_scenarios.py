"""Third-late, permission-approval, and guest-digest SMS on the mock driver."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.shared.auth.security import hash_password
from app.shared.testing_env import role_credential

BLOCK_B = "d032aad6-a203-5ea0-ba9a-3a9257edbfc8"
GATE_ID = "a11ce000-0000-4000-8000-000000000001"
WARDEN_ID = "e55fa000-0000-4000-8000-000000000005"
PROVOST_ID = "f66ab000-0000-4000-8000-000000000006"
AISHA_ID = "b22de000-0000-4000-8000-000000000002"
ZARA_ID = "b22de000-0000-4000-8000-000000000003"
ROOM_A = "d4400000-0000-4000-8000-000000000004"
ROOM_Z = "d4400000-0000-4000-8000-000000000005"
HOME_ID = "f8800000-0000-4000-8000-000000000041"
LATE_PERM_ID = "f8800000-0000-4000-8000-000000000042"
CREATED = "2026-09-30T00:00:00Z"
NOW = datetime(2026, 9, 30, 12, 30, tzinfo=timezone.utc)
DIGEST_TOKEN = "digest-token-0123456789abcdef"


class FrozenClock:
    def __init__(self, moment: datetime) -> None:
        self.moment = moment

    def utc_now(self) -> datetime:
        return self.moment


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _sign_in(client: TestClient, username: str, phrase: str) -> str:
    body: dict[str, str] = {}
    body["username"] = username
    body["password"] = phrase
    response = client.post("/api/v1/auth/login", json=body)
    assert response.status_code == 200
    return response.json()["access_token"]


def _user(
    connection: sqlite3.Connection,
    user_id: str,
    role: str,
    username: str,
    full_name: str,
    phrase: str,
    job: str | None,
) -> None:
    connection.execute(
        """
        INSERT INTO users (
          id, role, username, full_name, password_hash, status, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, 'active', ?, ?)
        """,
        (user_id, role, username, full_name, hash_password(phrase), CREATED, CREATED),
    )
    if job is not None:
        connection.execute(
            "INSERT INTO staff (user_id, job_title) VALUES (?, ?)",
            (user_id, job),
        )


def _resident(
    connection: sqlite3.Connection,
    user_id: str,
    enrolment: str,
    room_id: str,
    name: str,
    phone: str,
    qr: str,
    presence: str,
) -> None:
    connection.execute(
        """
        INSERT INTO users (
          id, role, username, full_name, password_hash, status, created_at, updated_at
        ) VALUES (?, 'resident', ?, ?, ?, 'active', ?, ?)
        """,
        (user_id, enrolment, name, hash_password(role_credential("resident")), CREATED, CREATED),
    )
    connection.execute(
        """
        INSERT INTO residents (
          user_id, enrolment_number, course, room_id, guardian_name, guardian_phone,
          qr_token, presence, created_at, updated_at
        ) VALUES (?, ?, 'B.A.', ?, 'Guardian', ?, ?, ?, ?, ?)
        """,
        (user_id, enrolment, room_id, phone, qr, presence, CREATED, CREATED),
    )


def _room(connection: sqlite3.Connection, room_id: str, number: str, label: str) -> None:
    connection.execute(
        """
        INSERT INTO rooms (id, block_id, number, label, bed_count, is_active)
        VALUES (?, ?, ?, ?, 2, 1)
        """,
        (room_id, BLOCK_B, number, label),
    )


def _outing(
    connection: sqlite3.Connection,
    outing_id: str,
    resident_id: str,
    status: str,
    *,
    exited_at: str,
    expected: str,
    grace: str,
    returned_at: str | None,
    hall_date: str,
) -> None:
    connection.execute(
        """
        INSERT INTO outings (
          id, resident_id, permission_id, type, status, destination_id, place,
          expected_return_at, grace_ends_at, exited_at, exit_recorded_by,
          returned_at, return_recorded_by, created_at, updated_at, cancelled_at, hall_date
        ) VALUES (
          ?, ?, NULL, 'ordinary', ?, NULL, 'Library',
          ?, ?, ?, ?,
          ?, ?, ?, ?, NULL, ?
        )
        """,
        (
            outing_id,
            resident_id,
            status,
            expected,
            grace,
            exited_at,
            GATE_ID,
            returned_at,
            None if returned_at is None else GATE_ID,
            exited_at,
            returned_at or exited_at,
            hall_date,
        ),
    )


def _late_row(
    connection: sqlite3.Connection,
    message_id: str,
    outing_id: str,
    resident_id: str,
    phone: str,
    created_at: str,
) -> None:
    connection.execute(
        """
        INSERT INTO guardian_messages (
          id, outing_id, resident_id, notice_type, dedupe_key, recipient_phone, body,
          driver, status, provider_reference, error, created_at
        ) VALUES (
          ?, ?, ?, 'late_notice', 'late:' || ?, ?, 'Earlier late.', 'mock', 'sent',
          'mock-earlier', NULL, ?
        )
        """,
        (message_id, outing_id, resident_id, outing_id, phone, created_at),
    )


def _notice_counts(path: Path) -> dict[tuple[str | None, str], int]:
    connection = sqlite3.connect(path)
    try:
        rows = connection.execute(
            """
            SELECT resident_id, notice_type, COUNT(*)
            FROM guardian_messages
            GROUP BY resident_id, notice_type
            """
        ).fetchall()
    finally:
        connection.close()
    return {(row[0], row[1]): row[2] for row in rows}


def test_third_late_in_the_academic_year_texts_the_guardian_once(
    database_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.main import app
    from app.shared import clock

    frozen = FrozenClock(NOW)
    monkeypatch.setattr(clock, "utc_now", frozen.utc_now)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        connection = sqlite3.connect(database_path)
        try:
            connection.execute("PRAGMA foreign_keys=ON;")
            _room(connection, ROOM_A, "204", "B-204")
            _room(connection, ROOM_Z, "205", "B-205")
            _user(connection, GATE_ID, "gate", "gate.fatima", "Fatima Khan", role_credential("gate"), "Gatekeeper")
            _user(connection, WARDEN_ID, "warden", "warden.sara", "Sara Malik", role_credential("warden"), "Warden")
            _resident(connection, AISHA_ID, "24-GLLB-118", ROOM_A, "Aisha Khan", "+919876543210", "bsj:v1:aisha", "outside")
            _resident(connection, ZARA_ID, "24-GLLB-119", ROOM_Z, "Zara Ali", "+919876543211", "bsj:v1:zara", "outside")
            # May is before 1 July, so it does not count toward this academic year.
            _outing(connection, "e7700000-0000-4000-8000-000000000013", AISHA_ID, "returned", exited_at="2026-05-15T08:00:00Z", expected="2026-05-15T10:00:00Z", grace="2026-05-15T10:30:00Z", returned_at="2026-05-15T12:00:00Z", hall_date="2026-05-15")
            _late_row(connection, "aa100000-0000-4000-8000-000000000013", "e7700000-0000-4000-8000-000000000013", AISHA_ID, "+919876543210", "2026-05-15T12:00:00Z")
            _outing(connection, "e7700000-0000-4000-8000-000000000012", AISHA_ID, "returned", exited_at="2026-08-01T08:00:00Z", expected="2026-08-01T10:00:00Z", grace="2026-08-01T10:30:00Z", returned_at="2026-08-01T12:00:00Z", hall_date="2026-08-01")
            _late_row(connection, "aa100000-0000-4000-8000-000000000012", "e7700000-0000-4000-8000-000000000012", AISHA_ID, "+919876543210", "2026-08-01T12:00:00Z")
            _outing(connection, "e7700000-0000-4000-8000-000000000011", AISHA_ID, "outside", exited_at="2026-09-30T10:00:00Z", expected="2026-09-30T11:30:00Z", grace="2026-09-30T12:00:00Z", returned_at=None, hall_date="2026-09-30")
            _outing(connection, "e7700000-0000-4000-8000-000000000022", ZARA_ID, "returned", exited_at="2026-08-02T08:00:00Z", expected="2026-08-02T10:00:00Z", grace="2026-08-02T10:30:00Z", returned_at="2026-08-02T12:00:00Z", hall_date="2026-08-02")
            _late_row(connection, "aa100000-0000-4000-8000-000000000022", "e7700000-0000-4000-8000-000000000022", ZARA_ID, "+919876543211", "2026-08-02T12:00:00Z")
            _outing(connection, "e7700000-0000-4000-8000-000000000023", ZARA_ID, "returned", exited_at="2026-09-10T08:00:00Z", expected="2026-09-10T10:00:00Z", grace="2026-09-10T10:30:00Z", returned_at="2026-09-10T12:00:00Z", hall_date="2026-09-10")
            _late_row(connection, "aa100000-0000-4000-8000-000000000023", "e7700000-0000-4000-8000-000000000023", ZARA_ID, "+919876543211", "2026-09-10T12:00:00Z")
            _outing(connection, "e7700000-0000-4000-8000-000000000021", ZARA_ID, "outside", exited_at="2026-09-30T09:00:00Z", expected="2026-09-30T11:00:00Z", grace="2026-09-30T11:30:00Z", returned_at=None, hall_date="2026-09-30")
            connection.commit()
        finally:
            connection.close()

        warden = _sign_in(client, "warden.sara", role_credential("warden"))
        late = client.get("/api/v1/register/late", headers=_bearer(warden))
        assert late.status_code == 200
        counts = _notice_counts(database_path)
        assert counts[(AISHA_ID, "late_notice")] == 3
        assert (AISHA_ID, "third_late") not in counts
        assert counts[(ZARA_ID, "late_notice")] == 3
        assert counts[(ZARA_ID, "third_late")] == 1

        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        try:
            body = connection.execute(
                """
                SELECT body, recipient_phone, year_key FROM guardian_messages
                WHERE resident_id = ? AND notice_type = 'third_late'
                """,
                (ZARA_ID,),
            ).fetchone()
            assert body["recipient_phone"] == "+919876543211"
            assert body["year_key"] == "2026-07-01"
            assert "Zara Ali" in body["body"]
            assert "B-205" in body["body"]
            assert "3" in body["body"]
            assert "1 July 2026" in body["body"]
            assert "Begum Sultan Jahan Hall" in body["body"]
            connection.execute(
                """
                UPDATE outings
                SET status = 'returned', returned_at = '2026-09-30T12:30:00Z',
                    return_recorded_by = ?, updated_at = '2026-09-30T12:30:00Z'
                WHERE id = 'e7700000-0000-4000-8000-000000000021'
                """,
                (GATE_ID,),
            )
            _outing(
                connection,
                "e7700000-0000-4000-8000-000000000024",
                ZARA_ID,
                "outside",
                exited_at="2026-09-30T11:40:00Z",
                expected="2026-09-30T12:10:00Z",
                grace="2026-09-30T12:20:00Z",
                returned_at=None,
                hall_date="2026-09-30",
            )
            connection.commit()
        finally:
            connection.close()

        again = client.get("/api/v1/register/late", headers=_bearer(warden))
        assert again.status_code == 200
        counts = _notice_counts(database_path)
        assert counts[(ZARA_ID, "late_notice")] == 4
        assert counts[(ZARA_ID, "third_late")] == 1


def test_approved_permission_texts_the_guardian_once(
    database_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.main import app
    from app.shared import clock

    monkeypatch.setattr(clock, "utc_now", FrozenClock(NOW).utc_now)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        connection = sqlite3.connect(database_path)
        try:
            connection.execute("PRAGMA foreign_keys=ON;")
            _room(connection, ROOM_A, "204", "B-204")
            _user(connection, PROVOST_ID, "provost", "provost.halima", "Halima Begum", role_credential("provost"), "Provost")
            _resident(connection, AISHA_ID, "24-GLLB-118", ROOM_A, "Aisha Khan", "+919876543210", "bsj:v1:aisha", "inside")
            connection.execute(
                """
                INSERT INTO permissions (
                  id, resident_id, type, status, short_place, destination_detail, address,
                  reason, departure_at, expected_return_at, decided_by, decided_at,
                  decision_note, created_at, updated_at
                ) VALUES
                  (?, ?, 'home_going', 'pending', 'Lucknow', NULL, '12 Park Road',
                   'Family visit.', '2026-10-01T02:30:00Z', '2026-10-03T12:30:00Z',
                   NULL, NULL, NULL, ?, ?),
                  (?, ?, 'late_night', 'pending', 'Library', NULL, NULL,
                   'Seminar.', '2026-09-30T14:00:00Z', '2026-09-30T18:00:00Z',
                   NULL, NULL, NULL, ?, ?)
                """,
                (HOME_ID, AISHA_ID, CREATED, CREATED, LATE_PERM_ID, AISHA_ID, CREATED, CREATED),
            )
            connection.commit()
        finally:
            connection.close()

        provost = _sign_in(client, "provost.halima", role_credential("provost"))
        headers = _bearer(provost)
        approved = client.post(
            f"/api/v1/permissions/{HOME_ID}/decision",
            headers=headers,
            json={"decision": "approved"},
        )
        assert approved.status_code == 200
        rejected = client.post(
            f"/api/v1/permissions/{LATE_PERM_ID}/decision",
            headers=headers,
            json={"decision": "rejected"},
        )
        assert rejected.status_code == 200

        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        try:
            rows = connection.execute(
                """
                SELECT permission_id, recipient_phone, body FROM guardian_messages
                WHERE notice_type = 'permission_approved'
                """
            ).fetchall()
            assert len(rows) == 1
            assert rows[0]["permission_id"] == HOME_ID
            assert rows[0]["recipient_phone"] == "+919876543210"
            assert "Aisha Khan" in rows[0]["body"]
            assert "home going" in rows[0]["body"]
            assert "B-204" in rows[0]["body"]
            assert "1 October 2026" in rows[0]["body"]
            assert "8:00 AM" in rows[0]["body"]
        finally:
            connection.close()

        from app.shared.sms import send_permission_approved_notice

        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA foreign_keys=ON;")
            again = send_permission_approved_notice(
                connection,
                permission_id=HOME_ID,
                now_text="2026-09-30T12:30:00Z",
                actor_user_id=PROVOST_ID,
            )
            assert again is False
            connection.commit()
        finally:
            connection.close()
        assert _notice_counts(database_path)[(AISHA_ID, "permission_approved")] == 1


def _guest(
    connection: sqlite3.Connection,
    stay_id: str,
    name: str,
    decided_at: str,
) -> None:
    connection.execute(
        """
        INSERT INTO guest_stays (
          id, host_resident_id, guest_name, relation, guest_start_date, guest_end_date, reason,
          status, payment_status, decided_by, decided_at, created_at, updated_at
        ) VALUES (
          ?, ?, ?, 'Aunt', '2026-10-02', '2026-10-04', 'Visit.',
          'approved', 'unpaid', ?, ?, ?, ?
        )
        """,
        (stay_id, AISHA_ID, name, PROVOST_ID, decided_at, decided_at, decided_at),
    )


def test_guest_digest_is_once_per_hall_date(
    database_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.main import app
    from app.shared import clock
    from app.shared.config import get_settings

    frozen = FrozenClock(NOW)
    monkeypatch.setattr(clock, "utc_now", frozen.utc_now)
    monkeypatch.setenv("SMS_DIGEST_TOKEN", DIGEST_TOKEN)
    get_settings.cache_clear()
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        connection = sqlite3.connect(database_path)
        try:
            connection.execute("PRAGMA foreign_keys=ON;")
            _room(connection, ROOM_A, "204", "B-204")
            _user(connection, PROVOST_ID, "provost", "provost.halima", "Halima Begum", role_credential("provost"), "Provost")
            _user(connection, WARDEN_ID, "warden", "warden.sara", "Sara Malik", role_credential("warden"), "Warden")
            _resident(connection, AISHA_ID, "24-GLLB-118", ROOM_A, "Aisha Khan", "+919876543210", "bsj:v1:aisha", "inside")
            _guest(connection, "ab120000-0000-4000-8000-000000000001", "Yesterday Guest", "2026-09-29T10:00:00Z")
            _guest(connection, "ab120000-0000-4000-8000-000000000002", "Today Guest", "2026-09-30T10:00:00Z")
            connection.commit()
        finally:
            connection.close()

        empty = client.post("/api/v1/admin/sms/guest-digest")
        assert empty.status_code == 401
        provost = _sign_in(client, "provost.halima", role_credential("provost"))
        headers = _bearer(provost)
        warden = _sign_in(client, "warden.sara", role_credential("warden"))
        refused = client.post("/api/v1/admin/sms/guest-digest", headers=_bearer(warden))
        assert refused.status_code == 403
        bad_day = client.patch(
            "/api/v1/admin/notifications",
            headers=headers,
            json={"academic_year_start": "02-31"},
        )
        assert bad_day.status_code == 422
        assert bad_day.json()["error"]["details"] == {"field": "academic_year_start"}
        bad_phone = client.patch(
            "/api/v1/admin/notifications",
            headers=headers,
            json={"office_sms_phones": ["9876543210"]},
        )
        assert bad_phone.status_code == 422
        assert bad_phone.json()["error"]["details"] == {"field": "office_sms_phones"}

        quiet = client.post("/api/v1/admin/sms/guest-digest", headers=headers)
        assert quiet.status_code == 204
        assert _notice_counts(database_path) == {}

        saved = client.patch(
            "/api/v1/admin/notifications",
            headers=headers,
            json={
                "academic_year_start": "07-01",
                "office_sms_phones": ["+919800000001", "+919800000002"],
                "guest_digest_hour": 20,
            },
        )
        assert saved.status_code == 200
        assert saved.json()["office_sms_phones"] == ["+919800000001", "+919800000002"]
        assert saved.json()["guest_digest_hour"] == 20
        assert "office_sms_phones" not in client.get("/api/v1/admin/settings", headers=headers).json()

        sent = client.post("/api/v1/admin/sms/guest-digest", headers=_bearer(DIGEST_TOKEN))
        assert sent.status_code == 200
        body = sent.json()
        assert body["hall_date"] == "2026-09-30"
        assert body["stay_count"] == 1
        assert body["message_count"] == 2
        assert body["truncated"] is False
        assert "Today Guest" in body_text(database_path)
        assert "Yesterday Guest" not in body_text(database_path)

        again = client.post("/api/v1/admin/sms/guest-digest", headers=headers)
        assert again.status_code == 204
        assert _notice_counts(database_path)[(None, "guest_digest")] == 2

        connection = sqlite3.connect(database_path)
        try:
            connection.execute("PRAGMA foreign_keys=ON;")
            _guest(connection, "ab120000-0000-4000-8000-000000000003", "Later Guest", "2026-09-30T13:00:00Z")
            connection.commit()
        finally:
            connection.close()
        held = client.post("/api/v1/admin/sms/guest-digest", headers=headers)
        assert held.status_code == 204
        assert "Later Guest" not in body_text(database_path)

        frozen.moment = datetime(2026, 10, 1, 15, 0, tzinfo=timezone.utc)
        provost = _sign_in(client, "provost.halima", role_credential("provost"))
        headers = _bearer(provost)
        nxt = client.post("/api/v1/admin/sms/guest-digest", headers=headers)
        assert nxt.status_code == 200
        assert nxt.json()["stay_count"] == 1
        assert nxt.json()["hall_date"] == "2026-10-01"
        texts = body_text(database_path)
        assert texts.count("Later Guest") == 2
        assert texts.count("Today Guest") == 2

        log = client.get("/api/v1/admin/sms?notice_type=guest_digest", headers=headers)
        assert log.status_code == 200
        assert log.json()["total"] == 4
        assert log.json()["items"][0]["resident_name"] is None
        assert log.json()["items"][0]["outing_id"] is None


def body_text(path: Path) -> str:
    connection = sqlite3.connect(path)
    try:
        rows = connection.execute(
            "SELECT body FROM guardian_messages WHERE notice_type = 'guest_digest'"
        ).fetchall()
    finally:
        connection.close()
    return "\n".join(row[0] for row in rows)


def test_guest_digest_retries_a_failed_day(
    database_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A failed digest may be sent again, and the next day still covers that window."""
    from app.main import app
    from app.shared import clock

    frozen = FrozenClock(NOW)
    monkeypatch.setattr(clock, "utc_now", frozen.utc_now)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        connection = sqlite3.connect(database_path)
        try:
            connection.execute("PRAGMA foreign_keys=ON;")
            _room(connection, ROOM_A, "204", "B-204")
            _user(
                connection,
                PROVOST_ID,
                "provost",
                "provost.halima",
                "Halima Begum",
                role_credential("provost"),
                "Provost",
            )
            _resident(
                connection,
                AISHA_ID,
                "24-GLLB-118",
                ROOM_A,
                "Aisha Khan",
                "+919876543210",
                "bsj:v1:aisha",
                "inside",
            )
            _guest(
                connection,
                "ab120000-0000-4000-8000-000000000011",
                "Failed Day Guest",
                "2026-09-30T10:00:00Z",
            )
            connection.execute(
                """
                UPDATE hall_settings
                SET office_sms_phones = '+919800000001'
                WHERE id = 'hall'
                """
            )
            connection.execute(
                """
                INSERT INTO guardian_messages (
                  id, outing_id, resident_id, permission_id, year_key, digest_hall_date,
                  notice_type, dedupe_key, recipient_phone, body,
                  driver, status, provider_reference, error, created_at
                ) VALUES (
                  'bb100000-0000-4000-8000-0000000000f1',
                  NULL, NULL, NULL, NULL, '2026-09-30',
                  'guest_digest', 'digest:2026-09-30:+919800000001', '+919800000001',
                  'Earlier failed digest.', 'dlt', 'failed', NULL,
                  'Live SMS driver is not configured in this build.',
                  '2026-09-30T14:00:00Z'
                )
                """
            )
            connection.commit()
        finally:
            connection.close()

        provost = _sign_in(client, "provost.halima", role_credential("provost"))
        headers = _bearer(provost)
        retry = client.post("/api/v1/admin/sms/guest-digest", headers=headers)
        assert retry.status_code == 200
        assert retry.json()["stay_count"] == 1
        assert retry.json()["message_count"] == 1
        assert "Failed Day Guest" in body_text(database_path)
        connection = sqlite3.connect(database_path)
        try:
            connection.row_factory = sqlite3.Row
            row = connection.execute(
                """
                SELECT id, status, body FROM guardian_messages
                WHERE dedupe_key = 'digest:2026-09-30:+919800000001'
                """
            ).fetchone()
            audit = connection.execute(
                """
                SELECT entity_id FROM audit_log
                WHERE action = 'sms.guest_digest'
                """
            ).fetchone()
        finally:
            connection.close()
        assert row is not None
        assert row["status"] == "sent"
        assert "Failed Day Guest" in row["body"]
        # A retry replaces the failed row and keeps its id. The audit names that row.
        assert row["id"] == "bb100000-0000-4000-8000-0000000000f1"
        assert audit is not None
        assert audit["entity_id"] == row["id"]

        again = client.post("/api/v1/admin/sms/guest-digest", headers=headers)
        assert again.status_code == 204

        frozen.moment = datetime(2026, 10, 1, 15, 0, tzinfo=timezone.utc)
        connection = sqlite3.connect(database_path)
        try:
            connection.execute("PRAGMA foreign_keys=ON;")
            connection.execute(
                """
                UPDATE guardian_messages
                SET status = 'failed', provider_reference = NULL,
                    error = 'Live SMS driver is not configured in this build.',
                    body = 'Failed again.'
                WHERE notice_type = 'guest_digest'
                """
            )
            _guest(
                connection,
                "ab120000-0000-4000-8000-000000000012",
                "Next Day Guest",
                "2026-10-01T10:00:00Z",
            )
            connection.commit()
        finally:
            connection.close()
        # No successful digest remains. The next hall day must still include
        # the failed day's approval, not only stays decided after midnight.
        provost = _sign_in(client, "provost.halima", role_credential("provost"))
        headers = _bearer(provost)
        nxt = client.post("/api/v1/admin/sms/guest-digest", headers=headers)
        assert nxt.status_code == 200
        texts = body_text(database_path)
        assert "Failed Day Guest" in texts
        assert "Next Day Guest" in texts


def test_guest_digest_truncates_a_long_list(
    database_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.main import app
    from app.shared import clock

    monkeypatch.setattr(clock, "utc_now", FrozenClock(NOW).utc_now)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        connection = sqlite3.connect(database_path)
        try:
            connection.execute("PRAGMA foreign_keys=ON;")
            _room(connection, ROOM_A, "204", "B-204")
            _user(connection, PROVOST_ID, "provost", "provost.halima", "Halima Begum", role_credential("provost"), "Provost")
            _resident(connection, AISHA_ID, "24-GLLB-118", ROOM_A, "Aisha Khan", "+919876543210", "bsj:v1:aisha", "inside")
            for index in range(12):
                _guest(
                    connection,
                    f"ab120000-0000-4000-8000-0000000000{index:02d}",
                    f"Guest {index:02d} With A Long Visiting Name",
                    f"2026-09-30T10:{index:02d}:00Z",
                )
            connection.execute(
                """
                UPDATE hall_settings
                SET office_sms_phones = '+919800000001'
                WHERE id = 'hall'
                """
            )
            connection.commit()
        finally:
            connection.close()

        provost = _sign_in(client, "provost.halima", role_credential("provost"))
        sent = client.post("/api/v1/admin/sms/guest-digest", headers=_bearer(provost))
        assert sent.status_code == 200
        assert sent.json()["stay_count"] == 12
        assert sent.json()["truncated"] is True
        text = body_text(database_path)
        assert len(text) <= 480
        assert "(12)" in text
        assert "Guest 00 With A Long Visiting Name" in text
        assert "+"+_hidden(text)+" more in app" in text or "more in app" in text
        assert "Guest 11 With A Long Visiting Name" not in text


def _hidden(text: str) -> str:
    marker = " more in app"
    end = text.rfind(marker)
    start = text.rfind("+", 0, end)
    return text[start + 1 : end]
