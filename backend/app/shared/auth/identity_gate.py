"""One check: a resident without an identity-document blob cannot use /api/v1/me.

Sign-in, refresh, logout, session reads, change-password, and push tokens sit
outside /api/v1/me, so they stay open. The upload, the metadata read, and
self-delete stay open without a blob so she can finish signup or leave. The
file download stays closed until the blob exists.
"""

from __future__ import annotations

import sqlite3

from app.shared.errors import ApiError

IDENTITY_DOCUMENT_REQUIRED = "Upload an identity document before using the hall."

# Exact path and method. The file download is not on this list.
IDENTITY_DOCUMENT_ALLOW = frozenset(
    {
        ("POST", "/api/v1/me/identity-document"),
        ("GET", "/api/v1/me/identity-document"),
        ("POST", "/api/v1/me/account/delete"),
    }
)


def refuse_without_identity_document(
    connection: sqlite3.Connection,
    *,
    role: str,
    user_id: str,
    method: str,
    path: str,
    has_identity_document: bool | None = None,
) -> None:
    if role != "resident" or not path.startswith("/api/v1/me/"):
        return
    if (method.upper(), path) in IDENTITY_DOCUMENT_ALLOW:
        return
    if has_identity_document is None:
        row = connection.execute(
            "SELECT 1 FROM resident_identity_documents WHERE resident_user_id = ?",
            (user_id,),
        ).fetchone()
        has_identity_document = row is not None
    if not has_identity_document:
        raise ApiError(403, "identity_document_required", IDENTITY_DOCUMENT_REQUIRED)
