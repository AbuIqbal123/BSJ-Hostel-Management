"""Multipart helper for a guest identity document in end-to-end checks."""

from __future__ import annotations

from fastapi.testclient import TestClient

PDF = b"%PDF-1.4\nguest-id\n"


def attach_guest_identity(
    client: TestClient,
    token: str,
    stay_id: str,
    *,
    content: bytes = PDF,
    filename: str = "passport.pdf",
    kind: str = "passport",
    note: str | None = "Front",
):
    data = {"kind": kind}
    if note is not None:
        data["note"] = note
    return client.post(
        f"/api/v1/me/guest-stays/{stay_id}/identity-document",
        headers={"Authorization": f"Bearer {token}"},
        files={"document": (filename, content, "application/pdf")},
        data=data,
    )
