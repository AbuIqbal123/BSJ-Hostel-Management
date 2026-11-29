"""A guest stay cannot be decided or admitted until the guest identity document is stored."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.residents.guests.tests.identity_http import PDF, attach_guest_identity
from app.shared.testing_env import role_credential

ARTIFACT = Path(__file__).resolve().parent / "artifacts" / "guest-stay-identity-document.json"
BLOCK_B = "d032aad6-a203-5ea0-ba9a-3a9257edbfc8"
ROOM_ID = "d4400000-0000-4000-8000-000000000004"
HOST_ID = "b22de000-0000-4000-8000-000000000002"
ROOMMATE_ID = "b22de000-0000-4000-8000-000000000012"
WARDEN_ID = "e55fa000-0000-4000-8000-000000000005"
GATE_ID = "a11ce000-0000-4000-8000-000000000001"
CREATED = "2026-09-30T00:00:00Z"
ARRIVAL_STAY = "aa100000-0000-4000-8000-0000000000d1"
GIF = b"GIF89a-not-a-photo"


class FrozenClock:
    def utc_now(self) -> datetime:
        return datetime(2026, 9, 30, 13, 0, tzinfo=timezone.utc)


def assert_error(response, status: int, code: str) -> None:
    assert response.status_code == status, response.text
    body = response.json()
    assert body["error"]["code"] == code


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def sign_in(client: TestClient, username: str, password: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def issue_people(path: Path) -> None:
    from app.shared.auth.security import hash_password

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
        people = (
            (GATE_ID, "gate", "gate.fatima", "Fatima Khan", role_credential("gate")),
            (WARDEN_ID, "warden", "warden.sara", "Sara Malik", role_credential("warden")),
            (HOST_ID, "resident", "24-GLLB-118", "Aisha Khan", role_credential("resident")),
            (ROOMMATE_ID, "resident", "24-BA-014", "Zaynab Ali", role_credential("roommate")),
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
            "INSERT INTO staff (user_id, job_title) VALUES (?, 'Gatekeeper')",
            (GATE_ID,),
        )
        connection.execute(
            "INSERT INTO staff (user_id, job_title) VALUES (?, 'Warden')",
            (WARDEN_ID,),
        )
        for user_id, enrolment, phone, token in (
            (HOST_ID, "24-GLLB-118", "+919876543210", "bsj:v1:test-aisha-guest-id"),
            (ROOMMATE_ID, "24-BA-014", "+919876543212", "bsj:v1:test-zaynab-guest-id"),
        ):
            connection.execute(
                """
                INSERT INTO residents (
                  user_id, enrolment_number, course, room_id, guardian_name, guardian_phone,
                  qr_token, presence, created_at, updated_at
                ) VALUES (?, ?, 'B.A.', ?, 'Guardian', ?, ?, 'inside', ?, ?)
                """,
                (user_id, enrolment, ROOM_ID, phone, token, CREATED, CREATED),
            )
        connection.commit()
    finally:
        connection.close()


WARDEN_TOKEN = "ExponentPushToken[warden-guest-id]"


def register_phone(client: TestClient, token: str, expo_token: str) -> None:
    response = client.post(
        "/api/v1/devices/push-token",
        headers=auth(token),
        json={"token": expo_token, "platform": "ios"},
    )
    assert response.status_code == 204, response.text


def notice_count(path: Path, stay_id: str) -> int:
    connection = sqlite3.connect(path)
    try:
        return connection.execute(
            "SELECT COUNT(*) FROM resident_notifications WHERE record_id = ?",
            (stay_id,),
        ).fetchone()[0]
    finally:
        connection.close()


def seed_arrival_stay(path: Path) -> None:
    connection = sqlite3.connect(path)
    try:
        connection.execute("PRAGMA foreign_keys=ON;")
        connection.execute(
            """
            INSERT INTO guest_stays (
              id, host_resident_id, guest_name, relation, guest_start_date, guest_end_date, reason,
              status, payment_status, payment_marked_by, payment_marked_at,
              decided_by, decided_at, decision_note,
              arrived_at, arrived_recorded_by, departed_at, departed_recorded_by,
              created_at, updated_at
            ) VALUES (
              ?, ?, 'Paid Guest', 'Aunt', '2026-09-30', '2026-10-02', 'Visit.',
              'approved', 'paid', ?, ?,
              ?, ?, NULL,
              NULL, NULL, NULL, NULL,
              ?, ?
            )
            """,
            (
                ARRIVAL_STAY,
                HOST_ID,
                WARDEN_ID,
                CREATED,
                WARDEN_ID,
                CREATED,
                CREATED,
                CREATED,
            ),
        )
        connection.commit()
    finally:
        connection.close()


def strip_identity(path: Path, stay_id: str) -> None:
    connection = sqlite3.connect(path)
    try:
        connection.execute("PRAGMA foreign_keys=ON;")
        connection.execute(
            "DELETE FROM guest_stay_identity_documents WHERE guest_stay_id = ?",
            (stay_id,),
        )
        connection.execute(
            """
            UPDATE guest_stays
            SET
              guest_identity_kind = NULL,
              guest_identity_note = NULL,
              guest_identity_original_name = NULL,
              guest_identity_content_type = NULL,
              guest_identity_uploaded_at = NULL,
              guest_identity_uploaded_by = NULL
            WHERE id = ?
            """,
            (stay_id,),
        )
        connection.commit()
    finally:
        connection.close()


def test_guest_stay_requires_an_identity_document(
    database_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    expected = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    from app.main import app
    from app.shared import clock, push

    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    push.SENT.clear()
    with TestClient(app) as client:
        issue_people(database_path)
        host = sign_in(client, "24-GLLB-118", role_credential("resident"))
        roommate = sign_in(client, "24-BA-014", role_credential("roommate"))
        warden = sign_in(client, "warden.sara", role_credential("warden"))
        gate = sign_in(client, "gate.fatima", role_credential("gate"))
        register_phone(client, warden, WARDEN_TOKEN)
        push.SENT.clear()

        created = client.post(
            "/api/v1/me/guest-stays",
            headers=auth(host),
            json={
                "guest_name": "Noor Khan",
                "relation": "Cousin",
                "guest_start_date": "2026-10-02",
                "guest_end_date": "2026-10-04",
                "reason": "Family wedding in Aligarh.",
            },
        )
        assert created.status_code == 201, created.text
        stay_id = created.json()["id"]
        assert created.json()["guest_identity_provided"] is False
        assert notice_count(database_path, stay_id) == 0
        assert not any(
            message["data"]["kind"] == "guest_stay_requested" for message in push.SENT
        )
        waiting = client.get(
            "/api/v1/me/guest-stays/awaiting-my-approval",
            headers=auth(roommate),
        )
        assert waiting.status_code == 200
        assert stay_id not in [item["id"] for item in waiting.json()["items"]]
        pending = client.get(
            "/api/v1/guest-stays?bucket=pending",
            headers=auth(warden),
        )
        assert pending.status_code == 200
        assert stay_id not in [item["id"] for item in pending.json()["items"]]
        inbox = client.get("/api/v1/register/notifications", headers=auth(warden))
        assert inbox.status_code == 200
        assert stay_id not in [item["record_id"] for item in inbox.json()["items"]]

        assert_error(
            client.post(
                f"/api/v1/me/guest-stays/{stay_id}/roommate-decision",
                headers=auth(roommate),
                json={"decision": "approved", "note": None},
            ),
            409,
            "identity_document_required",
        )
        assert_error(
            client.post(
                f"/api/v1/guest-stays/{stay_id}/decision",
                headers=auth(warden),
                json={"decision": "approved", "note": None},
            ),
            409,
            "identity_document_required",
        )

        gif = client.post(
            f"/api/v1/me/guest-stays/{stay_id}/identity-document",
            headers=auth(host),
            files={"document": ("card.gif", GIF, "image/gif")},
            data={"kind": "passport"},
        )
        assert_error(gif, 415, "unsupported_media_type")
        bad_kind = attach_guest_identity(client, host, stay_id, kind="license")
        assert_error(bad_kind, 422, "validation_error")

        uploaded = attach_guest_identity(
            client,
            host,
            stay_id,
            content=PDF,
            filename="rooms/passport.pdf",
            note="  Front  ",
        )
        assert uploaded.status_code == 201, uploaded.text
        body = uploaded.json()
        assert body["uploaded_by"] == HOST_ID
        shown = {key: body[key] for key in expected}
        assert shown == expected
        assert PDF not in uploaded.content

        got = client.get(f"/api/v1/me/guest-stays/{stay_id}", headers=auth(host))
        assert got.status_code == 200
        assert got.json()["guest_identity_provided"] is True
        listed = client.get("/api/v1/me/guest-stays", headers=auth(host))
        assert PDF not in listed.content
        card = next(item for item in listed.json()["items"] if item["id"] == stay_id)
        assert card["guest_identity_provided"] is True
        assert set(card) == {
            "id",
            "guest_name",
            "host_name",
            "host_room_label",
            "guest_start_date",
            "guest_end_date",
            "status",
            "payment_status",
            "bucket",
            "guest_identity_provided",
        }

        assert_error(
            client.get(
                f"/api/v1/me/guest-stays/{stay_id}/identity-document",
                headers=auth(roommate),
            ),
            404,
            "not_found",
        )
        assert_error(
            client.get(
                f"/api/v1/guest-stays/{stay_id}/identity-document",
                headers=auth(gate),
            ),
            403,
            "forbidden",
        )
        own = client.get(
            f"/api/v1/me/guest-stays/{stay_id}/identity-document/file",
            headers=auth(host),
        )
        assert own.status_code == 200
        assert own.content == PDF
        assert own.headers["cache-control"] == "private, no-store"
        assert own.headers["content-disposition"] == (
            f'attachment; filename="guest-identity-{stay_id}.pdf"'
        )
        office = client.get(
            f"/api/v1/guest-stays/{stay_id}/identity-document/file",
            headers=auth(warden),
        )
        assert office.status_code == 200
        assert office.content == PDF
        assert office.headers["cache-control"] == "private, no-store"
        assert office.headers["content-disposition"] == (
            f'attachment; filename="guest-identity-{stay_id}.pdf"'
        )

        assert notice_count(database_path, stay_id) == 1
        staff_pushes = [
            message
            for message in push.SENT
            if message["data"]["kind"] == "guest_stay_requested"
        ]
        assert len(staff_pushes) == 1
        assert staff_pushes[0]["to"] == WARDEN_TOKEN
        again = attach_guest_identity(client, host, stay_id, note=None)
        assert again.status_code == 200, again.text
        assert again.json()["note"] is None
        assert notice_count(database_path, stay_id) == 1
        assert (
            sum(message["data"]["kind"] == "guest_stay_requested" for message in push.SENT) == 1
        )

        decided = client.post(
            f"/api/v1/guest-stays/{stay_id}/decision",
            headers=auth(warden),
            json={"decision": "approved", "note": None},
        )
        assert decided.status_code == 200, decided.text
        assert decided.json()["status"] == "pending"

        seed_arrival_stay(database_path)
        strip_identity(database_path, ARRIVAL_STAY)
        assert_error(
            client.post(f"/api/v1/gate/guests/{ARRIVAL_STAY}/arrival", headers=auth(gate)),
            409,
            "identity_document_required",
        )
        attached = attach_guest_identity(client, host, ARRIVAL_STAY, note=None)
        assert attached.status_code == 201, attached.text
        arrived = client.post(
            f"/api/v1/gate/guests/{ARRIVAL_STAY}/arrival",
            headers=auth(gate),
        )
        assert arrived.status_code == 200, arrived.text
