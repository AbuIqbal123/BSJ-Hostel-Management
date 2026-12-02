"""Provost offboard frees the room and keeps history."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

from app.shared.testing_env import role_credential

PROVOST_ID = "f66ab000-0000-4000-8000-000000000006"
WARDEN_ID = "e55fa000-0000-4000-8000-000000000005"
AISHA_ID = "b22de000-0000-4000-8000-000000000002"
NOOR_ID = "c33ef000-0000-4000-8000-000000000003"
BLOCK_B = "d032aad6-a203-5ea0-ba9a-3a9257edbfc8"
ROOM_B204 = "d4400000-0000-4000-8000-000000000004"
ROOM_B205 = "d4400000-0000-4000-8000-000000000005"
LIBRARY = "fc2da7c5-8d65-5680-8034-d8acb69745eb"
RETURNED_OUTING = "e7700000-0000-4000-8000-000000000051"
PLANNED_OUTING = "e7700000-0000-4000-8000-000000000052"
PERMISSION_ID = "e7700000-0000-4000-8000-000000000061"
DEPARTED_GUEST = "e7700000-0000-4000-8000-000000000071"
IN_HALL_GUEST = "e7700000-0000-4000-8000-000000000072"
SMS_ID = "bb100000-0000-4000-8000-0000000000b2"
UNKNOWN_ID = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
CREATED = "2026-09-30T00:00:00Z"
OUTSIDE = "Return to the hall before this resident can leave."
GUEST = "A guest is still in the hall, so this resident cannot leave yet."
MISSING = "That record was not found."
FORBIDDEN = "This account cannot do that."


def assert_error(response, status: int, code: str, message: str | None = None) -> None:
    assert response.status_code == status
    body = response.json()
    assert body["error"]["code"] == code
    if message is not None:
        assert body["error"]["message"] == message


def _user(
    connection: sqlite3.Connection,
    user_id: str,
    role: str,
    username: str,
    full_name: str,
    password: str,
) -> None:
    from app.shared.auth.security import hash_password

    connection.execute(
        """
        INSERT INTO users (
          id, role, username, full_name, password_hash, status, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, 'active', ?, ?)
        """,
        (user_id, role, username, full_name, hash_password(password), CREATED, CREATED),
    )


def _resident(
    connection: sqlite3.Connection,
    user_id: str,
    enrolment: str,
    room_id: str,
    presence: str,
) -> None:
    connection.execute(
        """
        INSERT INTO residents (
          user_id, enrolment_number, course, room_id, phone, guardian_name, guardian_phone,
          qr_token, presence, created_at, updated_at
        ) VALUES (?, ?, 'B.A. LL.B. (Hons.)', ?, '+919876543210', 'Rashid Khan',
          '+919876543210', ?, ?, ?, ?)
        """,
        (user_id, enrolment, room_id, f"bsj:v1:{user_id}", presence, CREATED, CREATED),
    )


def _history(connection: sqlite3.Connection, resident_id: str) -> None:
    connection.execute(
        """
        INSERT INTO outings (
          id, resident_id, permission_id, type, status, destination_id, place,
          expected_return_at, grace_ends_at, exited_at, exit_recorded_by,
          returned_at, return_recorded_by, created_at, updated_at, cancelled_at, hall_date
        ) VALUES (
          ?, ?, NULL, 'ordinary', 'returned', ?, 'Maulana Azad Library',
          '2026-09-30T12:00:00Z', '2026-09-30T12:30:00Z',
          '2026-09-30T10:00:00Z', ?,
          '2026-09-30T12:45:00Z', ?, ?, ?, NULL, '2026-09-30'
        )
        """,
        (RETURNED_OUTING, resident_id, LIBRARY, PROVOST_ID, PROVOST_ID, CREATED, CREATED),
    )
    connection.execute(
        """
        INSERT INTO outings (
          id, resident_id, permission_id, type, status, destination_id, place,
          expected_return_at, grace_ends_at, exited_at, exit_recorded_by,
          returned_at, return_recorded_by, created_at, updated_at, cancelled_at, hall_date
        ) VALUES (
          ?, ?, NULL, 'ordinary', 'planned', ?, 'Shamshad Market',
          '2026-10-02T12:00:00Z', '2026-10-02T12:30:00Z',
          NULL, NULL, NULL, NULL, ?, ?, NULL, '2026-10-02'
        )
        """,
        (PLANNED_OUTING, resident_id, LIBRARY, CREATED, CREATED),
    )
    connection.execute(
        """
        INSERT INTO permissions (
          id, resident_id, type, status, short_place, reason,
          departure_at, expected_return_at, created_at, updated_at
        ) VALUES (
          ?, ?, 'late_night', 'pending', 'Library', 'Study',
          '2026-09-30T14:00:00Z', '2026-09-30T16:00:00Z', ?, ?
        )
        """,
        (PERMISSION_ID, resident_id, CREATED, CREATED),
    )
    connection.execute(
        """
        INSERT INTO guest_stays (
          id, host_resident_id, guest_name, relation, guest_start_date, guest_end_date, reason,
          status, payment_status, payment_marked_by, payment_marked_at,
          decided_by, decided_at, arrived_at, arrived_recorded_by,
          departed_at, departed_recorded_by, created_at, updated_at
        ) VALUES (
          ?, ?, 'Amina', 'Aunt', '2026-09-18', '2026-09-19', 'Visit',
          'departed', 'paid', ?, '2026-09-18T08:00:00Z',
          ?, '2026-09-17T08:00:00Z', '2026-09-18T10:00:00Z', ?,
          '2026-09-19T10:00:00Z', ?, ?, ?
        )
        """,
        (
            DEPARTED_GUEST,
            resident_id,
            PROVOST_ID,
            PROVOST_ID,
            PROVOST_ID,
            PROVOST_ID,
            CREATED,
            CREATED,
        ),
    )
    connection.execute(
        """
        INSERT INTO guardian_messages (
          id, outing_id, resident_id, notice_type, dedupe_key, recipient_phone, body,
          driver, status, provider_reference, error, created_at
        ) VALUES (
          ?, ?, ?, 'return_notice', 'return:' || ?, '+919876543210', 'Return body.',
          'mock', 'sent', 'mock-return', NULL, '2026-09-30T12:46:00Z'
        )
        """,
        (SMS_ID, RETURNED_OUTING, resident_id, RETURNED_OUTING),
    )


def issue_people(path: Path, *, outside: str | None = None, guest_in_hall: str | None = None) -> None:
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
        _user(connection, PROVOST_ID, "provost", "provost.halima", "Halima Begum", role_credential("provost"))
        _user(connection, WARDEN_ID, "warden", "warden.sara", "Sara Malik", role_credential("warden"))
        connection.execute(
            "INSERT INTO staff (user_id, job_title) VALUES (?, 'Provost'), (?, 'Warden')",
            (PROVOST_ID, WARDEN_ID),
        )
        _user(connection, AISHA_ID, "resident", "24-GLLB-118", "Aisha Khan", role_credential("resident"))
        _resident(connection, AISHA_ID, "24-GLLB-118", ROOM_B204, "outside" if outside == AISHA_ID else "inside")
        _user(connection, NOOR_ID, "resident", "24-BA-004", "Noor Fatima", role_credential("noor"))
        _resident(connection, NOOR_ID, "24-BA-004", ROOM_B205, "outside" if outside == NOOR_ID else "inside")
        _history(connection, AISHA_ID)
        if guest_in_hall is not None:
            connection.execute(
                """
                INSERT INTO guest_stays (
                  id, host_resident_id, guest_name, relation, guest_start_date, guest_end_date, reason,
                  status, payment_status, payment_marked_by, payment_marked_at,
                  decided_by, decided_at, arrived_at, arrived_recorded_by,
                  departed_at, departed_recorded_by, created_at, updated_at
                ) VALUES (
                  ?, ?, 'Sara Guest', 'Sister', '2026-09-28', '2026-09-29', 'Visit',
                  'approved', 'paid', ?, '2026-09-27T08:00:00Z',
                  ?, '2026-09-27T07:00:00Z', '2026-09-28T10:00:00Z', ?,
                  NULL, NULL, ?, ?
                )
                """,
                (IN_HALL_GUEST, guest_in_hall, PROVOST_ID, PROVOST_ID, PROVOST_ID, CREATED, CREATED),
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


def headers_for(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _stored(path: Path, resident_id: str) -> dict:
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    try:
        user = connection.execute(
            "SELECT username, full_name, status FROM users WHERE id = ?",
            (resident_id,),
        ).fetchone()
        profile = connection.execute(
            """
            SELECT enrolment_number, room_id, phone, guardian_name, qr_token,
                   identity_document_kind, presence
            FROM residents WHERE user_id = ?
            """,
            (resident_id,),
        ).fetchone()
        outings = {
            row["id"]: row["status"]
            for row in connection.execute(
                "SELECT id, status FROM outings WHERE resident_id = ?",
                (resident_id,),
            )
        }
        permission = connection.execute(
            "SELECT status FROM permissions WHERE id = ?",
            (PERMISSION_ID,),
        ).fetchone()
        guest = connection.execute(
            "SELECT status FROM guest_stays WHERE id = ?",
            (DEPARTED_GUEST,),
        ).fetchone()
        sms = connection.execute(
            "SELECT COUNT(*) AS n FROM guardian_messages WHERE resident_id = ?",
            (resident_id,),
        ).fetchone()["n"]
        blob = connection.execute(
            "SELECT COUNT(*) AS n FROM resident_identity_documents WHERE resident_user_id = ?",
            (resident_id,),
        ).fetchone()["n"]
        live = connection.execute(
            "SELECT COUNT(*) AS n FROM sessions WHERE user_id = ? AND revoked_at IS NULL",
            (resident_id,),
        ).fetchone()["n"]
        audits = connection.execute(
            """
            SELECT actor_user_id, summary FROM audit_log
            WHERE entity_id = ? AND action = 'resident.offboarded'
            """,
            (resident_id,),
        ).fetchall()
    finally:
        connection.close()
    return {
        "user": user,
        "profile": profile,
        "outings": outings,
        "permission": None if permission is None else permission["status"],
        "guest": None if guest is None else guest["status"],
        "sms": sms,
        "blob": blob,
        "live": live,
        "audits": [(row["actor_user_id"], row["summary"]) for row in audits],
    }


def test_provost_offboard_frees_the_bed_and_keeps_history(database_path: Path) -> None:
    from app.main import app

    with TestClient(app) as client:
        issue_people(database_path)
        assert_error(client.post(f"/api/v1/admin/residents/{AISHA_ID}/offboard"), 401, "unauthenticated")
        aisha = sign_in(client, "24-GLLB-118", role_credential("resident"))
        warden = sign_in(client, "warden.sara", role_credential("warden"))
        assert_error(
            client.post(
                f"/api/v1/admin/residents/{AISHA_ID}/offboard",
                headers=headers_for(warden["access_token"]),
            ),
            403,
            "forbidden",
            FORBIDDEN,
        )
        provost = sign_in(client, "provost.halima", role_credential("provost"))
        headers = headers_for(provost["access_token"])
        assert_error(
            client.post(f"/api/v1/admin/residents/{UNKNOWN_ID}/offboard", headers=headers),
            404,
            "not_found",
            MISSING,
        )
        assert_error(
            client.post(f"/api/v1/admin/residents/{WARDEN_ID}/offboard", headers=headers),
            404,
            "not_found",
            MISSING,
        )
        left = client.post(f"/api/v1/admin/residents/{AISHA_ID}/offboard", headers=headers)
        assert left.status_code == 200
        assert left.json() == {"id": AISHA_ID, "outcome": "ok"}
        assert_error(
            client.get("/api/v1/auth/me", headers=headers_for(aisha["access_token"])),
            401,
            "unauthenticated",
        )
        again = client.post(
            "/api/v1/auth/login",
            json={"username": "24-GLLB-118", "password": role_credential("resident")},
        )
        assert_error(again, 401, "unauthenticated")
        listed = client.get("/api/v1/admin/residents", headers=headers)
        assert listed.status_code == 200
        assert AISHA_ID not in {item["id"] for item in listed.json()["items"]}
        repeat = client.post(f"/api/v1/admin/residents/{AISHA_ID}/offboard", headers=headers)
        assert repeat.status_code == 200
        assert repeat.json() == {"id": AISHA_ID, "outcome": "ok"}
        # The enrolment is free again, so a new student signs herself up with it.
        created = client.post(
            "/api/v1/auth/onboard",
            data={
                "full_name": "Maryam Siddiqui",
                "enrolment_number": "24-GLLB-118",
                "password": role_credential("next"),
                "course": "B.A. LL.B. (Hons.)",
                "phone": "+919811110000",
                "block_id": BLOCK_B,
                "room_id": ROOM_B204,
                "guardian_name": "Imran Siddiqui",
                "guardian_phone": "+919811110001",
                "kind": "student_id",
            },
            files={"document": ("student-id.jpg", b"\xff\xd8\xff\xe0student-id", "application/octet-stream")},
        )
        assert created.status_code == 201
        assert created.json()["enrolment_number"] == "24-GLLB-118"
        nxt = sign_in(client, "24-GLLB-118", role_credential("next"))
        assert nxt["user"]["full_name"] == "Maryam Siddiqui"

    stored = _stored(database_path, AISHA_ID)
    assert stored["user"]["full_name"] == "Deleted account"
    assert stored["user"]["status"] == "suspended"
    assert stored["user"]["username"].startswith("deleted-")
    assert stored["profile"]["enrolment_number"] == stored["user"]["username"]
    assert stored["profile"]["room_id"] != ROOM_B204
    assert stored["profile"]["phone"] is None
    assert stored["profile"]["guardian_name"] == "Deleted"
    assert stored["profile"]["identity_document_kind"] is None
    assert stored["profile"]["presence"] == "inside"
    assert not str(stored["profile"]["qr_token"]).endswith(AISHA_ID)
    assert stored["outings"] == {RETURNED_OUTING: "returned", PLANNED_OUTING: "cancelled"}
    assert stored["permission"] == "cancelled"
    assert stored["guest"] == "departed"
    assert stored["sms"] == 1
    assert stored["blob"] == 0
    assert stored["live"] == 0
    assert stored["audits"] == [
        (PROVOST_ID, "Halima Begum offboarded resident Aisha Khan."),
    ]


def test_offboard_is_refused_while_she_is_outside(database_path: Path) -> None:
    from app.main import app

    with TestClient(app) as client:
        issue_people(database_path, outside=AISHA_ID)
        provost = sign_in(client, "provost.halima", role_credential("provost"))
        refused = client.post(
            f"/api/v1/admin/residents/{AISHA_ID}/offboard",
            headers=headers_for(provost["access_token"]),
        )
        assert_error(refused, 409, "account_in_use", OUTSIDE)
        still = sign_in(client, "24-GLLB-118", role_credential("resident"))
        assert still["user"]["full_name"] == "Aisha Khan"

    stored = _stored(database_path, AISHA_ID)
    assert stored["profile"]["room_id"] == ROOM_B204
    assert stored["profile"]["presence"] == "outside"
    assert stored["audits"] == []


def test_offboard_is_refused_while_a_guest_is_in_the_hall(database_path: Path) -> None:
    from app.main import app

    with TestClient(app) as client:
        issue_people(database_path, guest_in_hall=AISHA_ID)
        provost = sign_in(client, "provost.halima", role_credential("provost"))
        refused = client.post(
            f"/api/v1/admin/residents/{AISHA_ID}/offboard",
            headers=headers_for(provost["access_token"]),
        )
        assert_error(refused, 409, "account_in_use", GUEST)

    stored = _stored(database_path, AISHA_ID)
    assert stored["profile"]["room_id"] == ROOM_B204
    assert stored["user"]["username"] == "24-GLLB-118"
    assert stored["audits"] == []


def test_bulk_offboard_keeps_going_when_one_resident_is_outside(database_path: Path) -> None:
    from app.main import app

    with TestClient(app) as client:
        issue_people(database_path, outside=NOOR_ID)
        warden = sign_in(client, "warden.sara", role_credential("warden"))
        provost = sign_in(client, "provost.halima", role_credential("provost"))
        headers = headers_for(provost["access_token"])
        body = {
            "resident_ids": [AISHA_ID, NOOR_ID, UNKNOWN_ID, AISHA_ID],
        }
        assert_error(
            client.post(
                "/api/v1/admin/residents/offboard",
                headers=headers_for(warden["access_token"]),
                json=body,
            ),
            403,
            "forbidden",
            FORBIDDEN,
        )
        assert_error(
            client.post("/api/v1/admin/residents/offboard", headers=headers, json={}),
            422,
            "validation_error",
        )
        assert_error(
            client.post(
                "/api/v1/admin/residents/offboard",
                headers=headers,
                json={"resident_ids": []},
            ),
            422,
            "validation_error",
        )
        assert_error(
            client.post(
                "/api/v1/admin/residents/offboard",
                headers=headers,
                json={"resident_ids": [f"00000000-0000-4000-8000-{index:012d}" for index in range(101)]},
            ),
            422,
            "validation_error",
        )
        left = client.post("/api/v1/admin/residents/offboard", headers=headers, json=body)
        assert left.status_code == 200
        assert left.json() == {
            "results": [
                {"id": AISHA_ID, "outcome": "ok"},
                {"id": NOOR_ID, "outcome": "refused", "code": "account_in_use", "message": OUTSIDE},
                {"id": UNKNOWN_ID, "outcome": "refused", "code": "not_found", "message": MISSING},
                {"id": AISHA_ID, "outcome": "ok"},
            ]
        }
        noor = sign_in(client, "24-BA-004", role_credential("noor"))
        assert noor["user"]["full_name"] == "Noor Fatima"
        aisha = client.post(
            "/api/v1/auth/login",
            json={"username": "24-GLLB-118", "password": role_credential("resident")},
        )
        assert_error(aisha, 401, "unauthenticated")

    aisha_stored = _stored(database_path, AISHA_ID)
    noor_stored = _stored(database_path, NOOR_ID)
    assert aisha_stored["profile"]["room_id"] != ROOM_B204
    assert aisha_stored["audits"] == [
        (PROVOST_ID, "Halima Begum offboarded resident Aisha Khan."),
    ]
    assert aisha_stored["outings"][RETURNED_OUTING] == "returned"
    assert aisha_stored["sms"] == 1
    assert noor_stored["profile"]["room_id"] == ROOM_B205
    assert noor_stored["profile"]["presence"] == "outside"
    assert noor_stored["user"]["status"] == "active"
    assert noor_stored["audits"] == []
