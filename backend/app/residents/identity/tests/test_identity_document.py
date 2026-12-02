"""A resident cannot use the hall until her identity document is stored."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.shared.auth.tests.test_onboard import issue_rooms
from app.shared.testing_env import role_credential

ARTIFACT = Path(__file__).resolve().parent / "artifacts" / "resident-identity-document.json"
BLOCK_B = "d032aad6-a203-5ea0-ba9a-3a9257edbfc8"
ROOM_B = "d4400000-0000-4000-8000-000000000204"
NOW = datetime(2026, 9, 30, 12, 0, tzinfo=timezone.utc)
JPEG = b"\xff\xd8\xff\xe0aadhaar"
PDF = b"%PDF-1.4\nidentity"
GIF = b"GIF89a-not-a-photo"
PROVOST_ID = "f66ab000-0000-4000-8000-000000000006"
WARDEN_ID = "e55fa000-0000-4000-8000-000000000005"
GATE_ID = "c44de000-0000-4000-8000-000000000003"
CREATED = "2026-09-30T00:00:00Z"


class FrozenClock:
    def utc_now(self) -> datetime:
        return NOW


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _sign_in(client: TestClient, username: str, password: str) -> dict:
    response = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200
    return response.json()


def _upload(
    client: TestClient,
    token: str,
    content: bytes,
    filename: str,
    *,
    kind: str | None = "aadhaar",
    note: str | None = "Front",
    path: str = "/api/v1/me/identity-document",
) -> object:
    data: dict[str, str] = {}
    if kind is not None:
        data["kind"] = kind
    if note is not None:
        data["note"] = note
    return client.post(
        path,
        headers=_bearer(token),
        data=data,
        files={"document": (filename, content, "application/octet-stream")},
    )


def _seed_resident_without_document(
    path: Path,
    *,
    user_id: str,
    enrolment_number: str,
    full_name: str,
    password: str,
    course: str,
    phone: str,
    guardian_name: str,
    guardian_phone: str,
    qr_token: str,
) -> None:
    """Seed an active resident with no stored identity document."""
    from app.shared.auth.security import hash_password

    connection = sqlite3.connect(path)
    try:
        connection.execute("PRAGMA foreign_keys=ON;")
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
                ROOM_B,
                phone,
                guardian_name,
                guardian_phone,
                qr_token,
                CREATED,
                CREATED,
            ),
        )
        # Override conftest's fixture auto-grant so this resident starts without a document.
        connection.execute(
            "DELETE FROM resident_identity_documents WHERE resident_user_id = ?",
            (user_id,),
        )
        connection.execute(
            """
            UPDATE residents
            SET identity_document_kind = NULL,
                identity_document_note = NULL,
                identity_document_original_name = NULL,
                identity_document_content_type = NULL,
                identity_document_uploaded_at = NULL,
                identity_document_uploaded_by = NULL
            WHERE user_id = ?
            """,
            (user_id,),
        )
        connection.commit()
    finally:
        connection.close()


def _staff(path: Path) -> None:
    from app.shared.auth.security import hash_password

    connection = sqlite3.connect(path)
    try:
        connection.execute("PRAGMA foreign_keys=ON;")
        people = (
            (PROVOST_ID, "provost", "provost.halima", "Halima Begum", role_credential("provost"), "Provost"),
            (WARDEN_ID, "warden", "warden.sara", "Sara Malik", role_credential("warden"), "Warden"),
            (GATE_ID, "gate", "gate.fatima", "Fatima Gate", role_credential("gate"), "Gatekeeper"),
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
            connection.execute(
                "INSERT INTO staff (user_id, job_title) VALUES (?, ?)",
                (user_id, job),
            )
        connection.commit()
    finally:
        connection.close()


def _assert_error(response, status: int, code: str, message: str | None = None) -> None:
    assert response.status_code == status
    body = response.json()
    assert body["error"]["code"] == code
    if message is not None:
        assert body["error"]["message"] == message
        assert body["detail"] == message


def test_resident_uploads_her_identity_document(
    database_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    expected = json.loads(ARTIFACT.read_text(encoding="utf-8"))
    from app.main import app
    from app.shared import clock

    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    with TestClient(app) as client:
        issue_rooms(database_path)
        _staff(database_path)
        _seed_resident_without_document(
            database_path,
            user_id="a1100000-0000-4000-8000-000000000010",
            enrolment_number="24-GLLB-220",
            full_name="Fatima Noor",
            password=role_credential("onboard"),
            course="B.A. LL.B. (Hons.)",
            phone="+919811112222",
            guardian_name="Rashid Khan",
            guardian_phone="+919876543210",
            qr_token="bsj:v1:fatima-no-doc",
        )
        signed_in = _sign_in(client, "24-GLLB-220", role_credential("onboard"))
        token = signed_in["access_token"]
        resident_id = signed_in["user"]["id"]
        headers = _bearer(token)

        assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
        _assert_error(
            client.get("/api/v1/me/home", headers=headers),
            403,
            "identity_document_required",
            expected["required_message"],
        )
        _assert_error(
            client.get("/api/v1/me/identity-document", headers=headers),
            404,
            "not_found",
            expected["missing_message"],
        )
        _assert_error(
            client.get("/api/v1/me/identity-document/file", headers=headers),
            403,
            "identity_document_required",
            expected["required_message"],
        )
        logged_out = client.post("/api/v1/auth/logout", headers=headers)
        assert logged_out.status_code == 204

        signed_in = _sign_in(client, "24-GLLB-220", role_credential("onboard"))
        token = signed_in["access_token"]
        headers = _bearer(token)

        _assert_error(
            _upload(client, token, GIF, "card.gif"),
            415,
            "unsupported_media_type",
            expected["unsupported_message"],
        )
        _assert_error(
            _upload(client, token, JPEG, "aadhaar.jpg", kind="license"),
            422,
            "validation_error",
            expected["kind_message"],
        )
        _assert_error(
            _upload(client, token, JPEG, "aadhaar.jpg", note="x" * 201),
            422,
            "validation_error",
            expected["note_message"],
        )
        huge = b"\xff\xd8\xff" + b"x" * (2 * 1024 * 1024)
        _assert_error(_upload(client, token, huge, "big.jpg"), 413, "payload_too_large")

        uploaded = _upload(client, token, JPEG, "rooms/aadhaar.jpg", note="  Front  ")
        assert uploaded.status_code == 201
        body = uploaded.json()
        assert body["uploaded_by"] == resident_id
        shown = {key: body[key] for key in expected if key in body}
        assert shown == {
            "kind": expected["kind"],
            "note": expected["note"],
            "original_name": expected["original_name"],
            "content_type": expected["content_type"],
            "uploaded_at": expected["uploaded_at"],
        }
        assert "content" not in body

        home = client.get("/api/v1/me/home", headers=headers)
        assert home.status_code == 200
        assert JPEG not in home.content

        downloaded = client.get("/api/v1/me/identity-document/file", headers=headers)
        assert downloaded.status_code == 200
        assert downloaded.content == JPEG
        assert downloaded.headers["cache-control"] == "private, no-store"
        assert downloaded.headers["x-content-type-options"] == "nosniff"
        assert downloaded.headers["content-type"].startswith("image/jpeg")
        assert (
            downloaded.headers["content-disposition"]
            == f'attachment; filename="identity-document-{resident_id}.jpg"'
        )

        replaced = _upload(client, token, PDF, "proof.pdf", kind="passport", note=None)
        assert replaced.status_code == 200
        assert replaced.json()["content_type"] == "application/pdf"
        assert replaced.json()["kind"] == "passport"
        assert replaced.json()["note"] is None
        assert replaced.json()["original_name"] == "proof.pdf"

        warden = _sign_in(client, "warden.sara", role_credential("warden"))
        office = client.get(
            f"/api/v1/admin/residents/{resident_id}/identity-document/file",
            headers=_bearer(warden["access_token"]),
        )
        assert office.status_code == 200
        assert office.content == PDF
        assert office.headers["cache-control"] == "private, no-store"
        assert office.headers["x-content-type-options"] == "nosniff"
        assert (
            office.headers["content-disposition"]
            == f'attachment; filename="identity-document-{resident_id}.pdf"'
        )
        listed = client.get(
            "/api/v1/admin/residents",
            headers=_bearer(warden["access_token"]),
        )
        assert listed.status_code == 200
        assert PDF not in listed.content

        gate = _sign_in(client, "gate.fatima", role_credential("gate"))
        _assert_error(
            client.get(
                f"/api/v1/admin/residents/{resident_id}/identity-document/file",
                headers=_bearer(gate["access_token"]),
            ),
            403,
            "forbidden",
        )

        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        try:
            stored = connection.execute(
                """
                SELECT size_bytes, length(content) AS n
                FROM resident_identity_documents
                WHERE resident_user_id = ?
                """,
                (resident_id,),
            ).fetchone()
        finally:
            connection.close()
        assert stored["size_bytes"] == stored["n"] == len(PDF)

        deleted = client.post(
            "/api/v1/me/account/delete",
            headers=headers,
            json={"password": role_credential("onboard")},
        )
        assert deleted.status_code == 204
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        try:
            gone = connection.execute(
                "SELECT COUNT(*) AS n FROM resident_identity_documents WHERE resident_user_id = ?",
                (resident_id,),
            ).fetchone()
            meta = connection.execute(
                """
                SELECT identity_document_kind, identity_document_original_name
                FROM residents
                WHERE user_id = ?
                """,
                (resident_id,),
            ).fetchone()
        finally:
            connection.close()
        assert gone["n"] == 0
        assert meta["identity_document_kind"] is None
        assert meta["identity_document_original_name"] is None


def test_office_can_attach_the_identity_document(
    database_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.main import app
    from app.shared import clock

    monkeypatch.setattr(clock, "utc_now", FrozenClock().utc_now)
    with TestClient(app) as client:
        issue_rooms(database_path)
        _staff(database_path)
        _seed_resident_without_document(
            database_path,
            user_id="a1100000-0000-4000-8000-000000000011",
            enrolment_number="26-BA-001",
            full_name="Maryam Siddiqui",
            password=role_credential("resident-temp"),
            course="B.A.",
            phone="+919811112222",
            guardian_name="Yusuf Siddiqui",
            guardian_phone="+919800000001",
            qr_token="bsj:v1:maryam-no-doc",
        )
        resident = _sign_in(client, "26-BA-001", role_credential("resident-temp"))
        resident_id = resident["user"]["id"]
        _assert_error(
            client.get("/api/v1/me/home", headers=_bearer(resident["access_token"])),
            403,
            "identity_document_required",
        )

        warden = _sign_in(client, "warden.sara", role_credential("warden"))
        uploaded = _upload(
            client,
            warden["access_token"],
            JPEG,
            "student.png",
            kind="student_id",
            note=None,
            path=f"/api/v1/admin/residents/{resident_id}/identity-document",
        )
        assert uploaded.status_code == 201
        assert uploaded.json()["kind"] == "student_id"
        assert uploaded.json()["uploaded_by"] == warden["user"]["id"]
        assert uploaded.json()["content_type"] == "image/jpeg"
        home = client.get("/api/v1/me/home", headers=_bearer(resident["access_token"]))
        assert home.status_code == 200
        office = client.get(
            f"/api/v1/admin/residents/{resident_id}/identity-document",
            headers=_bearer(warden["access_token"]),
        )
        assert office.status_code == 200
        assert office.json()["original_name"] == "student.png"
