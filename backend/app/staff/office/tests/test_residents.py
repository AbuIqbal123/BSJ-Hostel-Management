"""Provost resident accounts and hall-pass reissue."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.shared.auth.password_rules import INDIAN_MOBILE_MESSAGE
from app.shared.testing_env import role_credential

ARTIFACT = Path(__file__).resolve().parent / "artifacts" / "admin-residents.json"
BLOCK_B = "d032aad6-a203-5ea0-ba9a-3a9257edbfc8"
PROVOST_ID = "f66ab000-0000-4000-8000-000000000006"
WARDEN_ID = "e55fa000-0000-4000-8000-000000000005"
AISHA_ID = "b22de000-0000-4000-8000-000000000002"
ROOM_B204 = "d4400000-0000-4000-8000-000000000004"
ROOM_B205 = "d4400000-0000-4000-8000-000000000005"
CREATED = "2026-09-30T00:00:00Z"
NOW = datetime(2026, 9, 30, 12, 0, tzinfo=timezone.utc)
AISHA_QR = "bsj:v1:test-resident-hall-pass"


class FrozenClock:
    def utc_now(self) -> datetime:
        return NOW


def assert_error(response, status: int, code: str) -> None:
    assert response.status_code == status
    body = response.json()
    assert set(body) == {"detail", "error"}
    assert body["detail"] == body["error"]["message"]
    assert isinstance(body["error"].get("request_id"), str) and body["error"]["request_id"]
    assert body["error"]["code"] == code


def _seed_resident(
    connection: sqlite3.Connection,
    *,
    user_id: str,
    enrolment_number: str,
    full_name: str,
    password: str,
    course: str,
    room_id: str,
    phone: str | None,
    guardian_name: str,
    guardian_phone: str,
    qr_token: str,
) -> None:
    """Insert one resident the way self-signup would leave her, without a document."""
    from app.shared.auth.security import hash_password

    connection.execute(
        """
        INSERT INTO users (
          id, role, username, full_name, password_hash, status, created_at, updated_at
        ) VALUES (?, 'resident', ?, ?, ?, 'active', ?, ?)
        """,
        (user_id, enrolment_number, full_name, hash_password(password), CREATED, CREATED),
    )
    connection.execute(
        """
        INSERT INTO residents (
          user_id, enrolment_number, course, room_id, phone, guardian_name,
          guardian_phone, qr_token, presence, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'inside', ?, ?)
        """,
        (
            user_id,
            enrolment_number,
            course,
            room_id,
            phone,
            guardian_name,
            guardian_phone,
            qr_token,
            CREATED,
            CREATED,
        ),
    )


def issue_people(path: Path) -> None:
    from app.shared.auth.security import hash_password

    connection = sqlite3.connect(path)
    try:
        connection.execute("PRAGMA foreign_keys=ON;")
        connection.execute(
            """
            INSERT INTO rooms (id, block_id, number, label, bed_count, is_active) VALUES
              (?, ?, '204', 'B-204', 2, 1),
              (?, ?, '205', 'B-205', 2, 1)
            """,
            (ROOM_B204, BLOCK_B, ROOM_B205, BLOCK_B),
        )
        people = (
            (PROVOST_ID, "provost", "provost.halima", "Halima Begum", role_credential("provost"), "Provost"),
            (WARDEN_ID, "warden", "warden.sara", "Sara Malik", role_credential("warden"), "Warden"),
        )
        for user_id, role, username, full_name, password, job in people:
            connection.execute(
                """
                INSERT INTO users (
                  id, role, username, full_name, password_hash, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, 'active', ?, ?)
                """,
                (user_id, role, username, full_name, hash_password(password), CREATED, CREATED),
            )
            if job is not None:
                connection.execute(
                    "INSERT INTO staff (user_id, job_title) VALUES (?, ?)",
                    (user_id, job),
                )
        _seed_resident(
            connection,
            user_id=AISHA_ID,
            enrolment_number="24-GLLB-118",
            full_name="Aisha Khan",
            password=role_credential("resident"),
            course="B.A. LL.B. (Hons.)",
            room_id=ROOM_B204,
            phone=None,
            guardian_name="Rashid Khan",
            guardian_phone="+919876543210",
            qr_token=AISHA_QR,
        )
        connection.commit()
    finally:
        connection.close()


def sign_in(client: TestClient, username: str, password: str) -> dict:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200
    return response.json()


def test_admin_residents(database_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    expected = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    from app.main import app
    from app.shared import clock

    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    with TestClient(app) as client:
        issue_people(database_path)

        assert_error(client.get("/api/v1/admin/residents"), 401, "unauthenticated")
        aisha = sign_in(client, "24-GLLB-118", role_credential("resident"))
        assert_error(
            client.get(
                "/api/v1/admin/residents",
                headers={"Authorization": f"Bearer {aisha['access_token']}"},
            ),
            403,
            "forbidden",
        )
        warden = sign_in(client, "warden.sara", role_credential("warden"))
        warden_headers = {"Authorization": f"Bearer {warden['access_token']}"}
        warden_list = client.get("/api/v1/admin/residents", headers=warden_headers)
        assert warden_list.status_code == 200
        assert_error(
            client.patch(
                f"/api/v1/admin/residents/{AISHA_ID}",
                headers=warden_headers,
                json={"status": "suspended"},
            ),
            403,
            "forbidden",
        )
        assert_error(
            client.patch(
                f"/api/v1/admin/residents/{AISHA_ID}",
                headers=warden_headers,
                json={"status": "active"},
            ),
            403,
            "forbidden",
        )

        provost = sign_in(client, "provost.halima", role_credential("provost"))
        headers = {"Authorization": f"Bearer {provost['access_token']}"}

        listed = client.get("/api/v1/admin/residents", headers=headers)
        assert listed.status_code == 200
        assert listed.json()["total"] == 1
        assert listed.json()["items"][0]["id"] == AISHA_ID
        assert listed.json()["items"][0]["phone"] is None
        assert "hall_pass" not in listed.json()["items"][0]
        assert "qr" not in json.dumps(listed.json()).lower()

        # Maryam is seeded directly; she signed herself up outside this test,
        # because the office no longer creates residents.
        maryam_id = "c33de000-0000-4000-8000-000000000003"
        first_qr = "bsj:v1:test-maryam-hall-pass"
        connection = sqlite3.connect(database_path)
        try:
            connection.execute("PRAGMA foreign_keys=ON;")
            _seed_resident(
                connection,
                user_id=maryam_id,
                enrolment_number="26-BA-001",
                full_name=expected["create"]["full_name"],
                password=role_credential("resident-temp"),
                course=expected["create"]["course"],
                room_id=ROOM_B205,
                phone=expected["create"]["phone"],
                guardian_name=expected["create"]["guardian_name"],
                guardian_phone=expected["create"]["guardian_phone"],
                qr_token=first_qr,
            )
            connection.commit()
        finally:
            connection.close()
        account = client.get(f"/api/v1/admin/residents/{maryam_id}", headers=headers)
        assert account.status_code == 200
        assert account.json()["enrolment_number"] == "26-BA-001"
        assert account.json()["room_label"] == "B-205"
        assert account.json()["status"] == "active"
        assert account.json()["presence"] == "inside"
        assert account.json()["phone"] == expected["create"]["phone"]

        searched = client.get(
            f"/api/v1/admin/residents?q={expected['search_q']}",
            headers=headers,
        )
        assert searched.status_code == 200
        assert searched.json()["total"] == 1
        assert searched.json()["items"][0]["id"] == maryam_id

        got = client.get(f"/api/v1/admin/residents/{maryam_id}", headers=headers)
        assert got.status_code == 200
        assert got.json()["id"] == maryam_id
        assert got.json()["phone"] == expected["create"]["phone"]
        assert "qr" not in json.dumps(got.json()).lower()

        assert_error(
            client.get(
                "/api/v1/admin/residents/00000000-0000-4000-8000-000000000099",
                headers=headers,
            ),
            404,
            "not_found",
        )

        maryam_session = sign_in(client, "26-BA-001", role_credential("resident-temp"))
        maryam_refresh = maryam_session["refresh_token"]

        patched = client.patch(
            f"/api/v1/admin/residents/{maryam_id}",
            headers=headers,
            json={
                "room_id": ROOM_B204,
                "phone": "+919833334444",
            },
        )
        assert patched.status_code == 200
        assert patched.json()["course"] == "B.A."
        assert patched.json()["enrolment_number"] == "26-BA-001"
        assert patched.json()["room_label"] == "B-204"
        assert patched.json()["phone"] == "+919833334444"

        still_login = sign_in(client, "26-BA-001", role_credential("resident-temp"))
        assert still_login["access_token"]
        maryam_access = still_login["access_token"]

        suspended = client.patch(
            f"/api/v1/admin/residents/{maryam_id}",
            headers=headers,
            json={"status": "suspended"},
        )
        assert suspended.status_code == 200
        assert suspended.json()["status"] == "suspended"

        refresh = client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": maryam_refresh},
        )
        assert_error(refresh, 401, "unauthenticated")

        reinstated = client.patch(
            f"/api/v1/admin/residents/{maryam_id}",
            headers=headers,
            json={"status": "active"},
        )
        assert reinstated.status_code == 200
        assert reinstated.json()["status"] == "active"
        assert_error(
            client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {maryam_access}"}),
            401,
            "unauthenticated",
        )
        maryam_after = sign_in(client, "26-BA-001", role_credential("resident-temp"))
        assert (
            client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {maryam_after['access_token']}"},
            ).status_code
            == 200
        )

        reissued = client.post(
            f"/api/v1/admin/residents/{maryam_id}/hall-pass/reissue",
            headers=headers,
        )
        assert reissued.status_code == 200
        assert reissued.json()["qr_payload"].startswith("bsj:v1:")
        assert reissued.json()["qr_payload"] != first_qr
        new_qr = reissued.json()["qr_payload"]

        connection = sqlite3.connect(database_path)
        try:
            stored = connection.execute(
                "SELECT qr_token, enrolment_number, course FROM residents WHERE user_id = ?",
                (maryam_id,),
            ).fetchone()
            username = connection.execute(
                "SELECT username, status FROM users WHERE id = ?",
                (maryam_id,),
            ).fetchone()
            actions = [
                row[0]
                for row in connection.execute(
                    """
                    SELECT action FROM audit_log
                    WHERE action IN (
                      'resident.created', 'resident.updated',
                      'resident.suspended', 'resident.reinstated',
                      'hall_pass.reissued'
                    )
                    ORDER BY occurred_at, rowid
                    """
                )
            ]
            old_alive = connection.execute(
                "SELECT COUNT(*) FROM residents WHERE qr_token = ?",
                (first_qr,),
            ).fetchone()[0]
        finally:
            connection.close()
        assert stored[0] == new_qr
        assert stored[1] == "26-BA-001"
        assert stored[2] == "B.A."
        assert username == ("26-BA-001", "active")
        assert old_alive == 0
        # Maryam signed herself up, so no 'resident.created' audit row exists;
        # her first recorded office action is the room and phone update.
        assert actions[0] == "resident.updated"
        assert "resident.suspended" in actions
        assert "resident.reinstated" in actions
        assert actions[-1] == "hall_pass.reissued"


def test_null_resident_fields_and_retired_room(
    database_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    expected = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    from app.main import app
    from app.shared import clock

    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    with TestClient(app) as client:
        issue_people(database_path)
        connection = sqlite3.connect(database_path)
        try:
            connection.execute(
                "UPDATE rooms SET is_active = 0 WHERE id = ?",
                (ROOM_B205,),
            )
            connection.commit()
        finally:
            connection.close()

        provost = sign_in(client, "provost.halima", role_credential("provost"))
        headers = {"Authorization": f"Bearer {provost['access_token']}"}

        refused_name = client.patch(
            f"/api/v1/admin/residents/{AISHA_ID}",
            headers=headers,
            json={"full_name": "Someone Else"},
        )
        assert_error(refused_name, 422, "validation_error")

        refused_enrolment = client.patch(
            f"/api/v1/admin/residents/{AISHA_ID}",
            headers=headers,
            json={"enrolment_number": "26-XX-999"},
        )
        assert_error(refused_enrolment, 422, "validation_error")

        refused_course = client.patch(
            f"/api/v1/admin/residents/{AISHA_ID}",
            headers=headers,
            json={"course": None},
        )
        assert_error(refused_course, 422, "validation_error")

        kept = client.get(f"/api/v1/admin/residents/{AISHA_ID}", headers=headers)
        assert kept.status_code == 200
        assert kept.json()["full_name"] == "Aisha Khan"
        assert kept.json()["course"] == "B.A. LL.B. (Hons.)"
        assert kept.json()["enrolment_number"] == "24-GLLB-118"
        assert kept.json()["phone"] is None

        set_phone = client.patch(
            f"/api/v1/admin/residents/{AISHA_ID}",
            headers=headers,
            json={"phone": expected["create"]["phone"]},
        )
        assert set_phone.status_code == 200
        assert set_phone.json()["phone"] == expected["create"]["phone"]

        cleared_phone = client.patch(
            f"/api/v1/admin/residents/{AISHA_ID}",
            headers=headers,
            json={"phone": None},
        )
        assert_error(cleared_phone, 422, "validation_error")
        assert cleared_phone.json()["error"]["message"] == "Phone is required."

        for field in ("phone", "guardian_phone"):
            foreign = client.patch(
                f"/api/v1/admin/residents/{AISHA_ID}",
                headers=headers,
                json={field: "+447911123456"},
            )
            assert_error(foreign, 422, "validation_error")
            assert foreign.json()["error"]["details"] == {"field": field}
            assert foreign.json()["error"]["message"] == INDIAN_MOBILE_MESSAGE

        indian = client.patch(
            f"/api/v1/admin/residents/{AISHA_ID}",
            headers=headers,
            json={"phone": "+919811112222", "guardian_phone": "+919876543210"},
        )
        assert indian.status_code == 200
        assert indian.json()["phone"] == "+919811112222"
        assert indian.json()["guardian_phone"] == "+919876543210"
        assert indian.json()["full_name"] == "Aisha Khan"

        moved = client.patch(
            f"/api/v1/admin/residents/{AISHA_ID}",
            headers=headers,
            json={"room_id": ROOM_B205},
        )
        assert_error(moved, 409, "room_inactive")
        assert moved.json()["error"]["message"] == "That room is not in use."

        stayed = client.get(f"/api/v1/admin/residents/{AISHA_ID}", headers=headers)
        assert stayed.status_code == 200
        assert stayed.json()["room_id"] == ROOM_B204
        assert stayed.json()["room_label"] == "B-204"
        assert stayed.json()["full_name"] == "Aisha Khan"


def test_list_hides_deleted_accounts_not_usernames(
    database_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.main import app
    from app.shared import clock

    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    with TestClient(app) as client:
        issue_people(database_path)
        connection = sqlite3.connect(database_path)
        try:
            connection.execute(
                "UPDATE users SET username = 'deleted-118' WHERE id = ?",
                (AISHA_ID,),
            )
            connection.commit()
        finally:
            connection.close()
        provost = sign_in(client, "provost.halima", role_credential("provost"))
        headers = {"Authorization": f"Bearer {provost['access_token']}"}

        listed = client.get("/api/v1/admin/residents", headers=headers)
        assert [item["id"] for item in listed.json()["items"]] == [AISHA_ID]

        aisha = sign_in(client, "deleted-118", role_credential("resident"))
        deleted = client.post(
            "/api/v1/me/account/delete",
            headers={"Authorization": f"Bearer {aisha['access_token']}"},
            json={"password": role_credential("resident")},
        )
        assert deleted.status_code == 204
        after = client.get("/api/v1/admin/residents", headers=headers)
        assert after.json()["total"] == 0


def test_room_move_auto_approves_when_office_already_said_yes(
    database_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """PATCH host into an empty room after office yes: stay becomes approved."""
    from app.main import app
    from app.residents.guests.decisions import apply_decision
    from app.shared import clock
    from app.shared.auth.security import hash_password

    roommate_id = "b22de000-0000-4000-8000-000000000012"
    empty_room = "d4400000-0000-4000-8000-000000000006"
    stay_id = "aa220000-0000-4000-8000-0000000000a1"
    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    with TestClient(app) as client:
        issue_people(database_path)
        connection = sqlite3.connect(database_path)
        try:
            connection.execute("PRAGMA foreign_keys=ON;")
            connection.execute(
                """
                INSERT INTO rooms (id, block_id, number, label, bed_count, is_active)
                VALUES (?, ?, '206', 'B-206', 2, 1)
                """,
                (empty_room, BLOCK_B),
            )
            connection.execute(
                """
                INSERT INTO users (
                  id, role, username, full_name, password_hash, status, created_at, updated_at
                ) VALUES (?, 'resident', '24-BA-014', 'Zaynab Ali', ?, 'active', ?, ?)
                """,
                (roommate_id, hash_password(role_credential("roommate")), CREATED, CREATED),
            )
            connection.execute(
                """
                INSERT INTO residents (
                  user_id, enrolment_number, course, room_id, guardian_name, guardian_phone,
                  qr_token, presence, created_at, updated_at
                ) VALUES (?, '24-BA-014', 'B.A.', ?, 'Imran Ali', '+919876543212', ?, 'inside', ?, ?)
                """,
                (roommate_id, ROOM_B204, "bsj:v1:roommate", CREATED, CREATED),
            )
            connection.execute(
                """
                INSERT INTO guest_stays (
                  id, host_resident_id, guest_name, relation, guest_start_date, guest_end_date, reason,
                  status, payment_status, created_at, updated_at
                ) VALUES (
                  ?, ?, 'Amina Yusuf', 'Cousin', '2026-10-10', '2026-10-12', 'Family visit.',
                  'pending', 'unpaid', ?, ?
                )
                """,
                (stay_id, AISHA_ID, CREATED, CREATED),
            )
            apply_decision(
                connection,
                guest_stay_id=stay_id,
                actor_user_id=PROVOST_ID,
                role="provost",
                decision="approved",
                note=None,
                now_text=CREATED,
            )
            assert (
                connection.execute(
                    "SELECT status FROM guest_stays WHERE id = ?",
                    (stay_id,),
                ).fetchone()[0]
                == "pending"
            )
            connection.commit()
        finally:
            connection.close()

        provost = sign_in(client, "provost.halima", role_credential("provost"))
        moved = client.patch(
            f"/api/v1/admin/residents/{AISHA_ID}",
            headers={"Authorization": f"Bearer {provost['access_token']}"},
            json={"room_id": empty_room},
        )
        assert moved.status_code == 200
        assert moved.json()["room_id"] == empty_room

        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        try:
            stay = connection.execute(
                "SELECT status FROM guest_stays WHERE id = ?",
                (stay_id,),
            ).fetchone()
            assert stay["status"] == "approved"
            audit = connection.execute(
                """
                SELECT action FROM audit_log
                WHERE entity_id = ? AND action = 'guest_stay.approved'
                """,
                (stay_id,),
            ).fetchone()
            assert audit is not None
            notice = connection.execute(
                """
                SELECT kind, decision FROM resident_notifications
                WHERE record_id = ? AND resident_id = ?
                """,
                (stay_id, AISHA_ID),
            ).fetchone()
            assert tuple(notice) == ("guest_stay_decided", "approved")
        finally:
            connection.close()


def test_old_hall_pass_is_refused_after_reissue(
    database_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.main import app
    from app.shared import clock
    from app.shared.auth.security import hash_password

    gate_id = "a11ce000-0000-4000-8000-000000000001"
    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    with TestClient(app) as client:
        issue_people(database_path)
        connection = sqlite3.connect(database_path)
        try:
            connection.execute(
                """
                INSERT INTO users (
                  id, role, username, full_name, password_hash, status, created_at, updated_at
                ) VALUES (?, 'gate', 'gate.fatima', 'Fatima Khan', ?, 'active', ?, ?)
                """,
                (gate_id, hash_password(role_credential("gate")), CREATED, CREATED),
            )
            connection.execute(
                "INSERT INTO staff (user_id, job_title) VALUES (?, 'Gatekeeper')",
                (gate_id,),
            )
            connection.commit()
        finally:
            connection.close()
        provost = sign_in(client, "provost.halima", role_credential("provost"))
        reissued = client.post(
            f"/api/v1/admin/residents/{AISHA_ID}/hall-pass/reissue",
            headers={"Authorization": f"Bearer {provost['access_token']}"},
        )
        assert reissued.status_code == 200
        new_qr = reissued.json()["qr_payload"]
        assert new_qr.startswith("bsj:v1:")
        assert new_qr != AISHA_QR
        gate = sign_in(client, "gate.fatima", role_credential("gate"))
        headers = {"Authorization": f"Bearer {gate['access_token']}"}
        old = client.post(
            "/api/v1/gate/scans",
            headers=headers,
            json={"qr_payload": AISHA_QR},
        )
        assert_error(old, 404, "unknown_hall_pass")
        current = client.post(
            "/api/v1/gate/scans",
            headers=headers,
            json={"qr_payload": new_qr},
        )
        assert current.status_code == 409
        assert current.json()["error"]["code"] == "no_outing_planned"


def test_office_cannot_create_a_resident(
    database_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The office no longer creates student accounts; self-signup is the only way in."""
    expected = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    from app.main import app
    from app.shared import clock

    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    with TestClient(app) as client:
        issue_people(database_path)
        provost = sign_in(client, "provost.halima", role_credential("provost"))
        headers = {"Authorization": f"Bearer {provost['access_token']}"}
        refused = client.post(
            "/api/v1/admin/residents",
            headers=headers,
            json={
                **expected["create"],
                "room_id": ROOM_B205,
                "temporary_password": role_credential("resident-temp"),
            },
        )
        assert_error(refused, 405, "method_not_allowed")
        listed = client.get("/api/v1/admin/residents", headers=headers)
        assert listed.status_code == 200
        assert listed.json()["total"] == 1
        assert listed.json()["items"][0]["id"] == AISHA_ID
