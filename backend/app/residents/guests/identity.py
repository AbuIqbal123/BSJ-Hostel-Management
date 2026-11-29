"""Guest identity document: one blob per stay, metadata on the stay row.

Lists read the stay row. They do not join the blob. Replacing the file writes
both again, so a second upload ends in the same shape as the first.
"""

from __future__ import annotations

import sqlite3

from starlette.responses import Response

from app.residents.identity.documents import KINDS, STORED_TYPES, IdentityMetadata, IdentityUpload
from app.shared import documents
from app.shared.errors import ApiError

# Stays without this column set are not offered to roommates or staff.
PRESENT_SQL = "guest_stays.guest_identity_uploaded_at IS NOT NULL"

DECISION_REQUIRED = (
    "Upload the guest's identity document before this stay can be approved or rejected."
)
ARRIVAL_REQUIRED = "Upload the guest's identity document before this guest can enter."
_NOT_EDITABLE = (
    "An identity document can be stored only before the guest arrives, "
    "while the stay is pending or approved."
)
_MISSING = "No identity document is stored for this stay."


def identity_stored(connection: sqlite3.Connection, guest_stay_id: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM guest_stay_identity_documents WHERE guest_stay_id = ?",
        (guest_stay_id,),
    ).fetchone()
    return row is not None


def identity_required(message: str) -> ApiError:
    return ApiError(409, "identity_document_required", message)


def missing_document() -> ApiError:
    return ApiError(404, "not_found", _MISSING)


def not_editable() -> ApiError:
    return ApiError(409, "not_editable", _NOT_EDITABLE)


def save_guest_identity(
    connection: sqlite3.Connection,
    *,
    guest_stay_id: str,
    upload: IdentityUpload,
    uploaded_by: str,
    now_text: str,
) -> bool:
    """Upsert the blob and the stay metadata. True when no blob was stored yet."""
    existed = identity_stored(connection, guest_stay_id)
    original_name = documents.display_filename(upload.filename, fallback="identity-document")
    connection.execute(
        """
        INSERT INTO guest_stay_identity_documents (guest_stay_id, content, size_bytes)
        VALUES (?, ?, ?)
        ON CONFLICT(guest_stay_id) DO UPDATE SET
          content = excluded.content,
          size_bytes = excluded.size_bytes
        """,
        (guest_stay_id, upload.content, len(upload.content)),
    )
    connection.execute(
        """
        UPDATE guest_stays
        SET
          guest_identity_kind = ?,
          guest_identity_note = ?,
          guest_identity_original_name = ?,
          guest_identity_content_type = ?,
          guest_identity_uploaded_at = ?,
          guest_identity_uploaded_by = ?,
          updated_at = ?
        WHERE id = ?
        """,
        (
            upload.kind,
            upload.note,
            original_name,
            upload.content_type,
            now_text,
            uploaded_by,
            now_text,
            guest_stay_id,
        ),
    )
    return not existed


def load_guest_identity(
    connection: sqlite3.Connection, guest_stay_id: str
) -> IdentityMetadata | None:
    """Metadata when the blob row exists. None when the document is missing."""
    if not identity_stored(connection, guest_stay_id):
        return None
    row = connection.execute(
        """
        SELECT
          guest_identity_kind,
          guest_identity_note,
          guest_identity_original_name,
          guest_identity_content_type,
          guest_identity_uploaded_at,
          guest_identity_uploaded_by
        FROM guest_stays
        WHERE id = ?
        """,
        (guest_stay_id,),
    ).fetchone()
    if row is None:
        return None
    kind = row["guest_identity_kind"]
    content_type = row["guest_identity_content_type"]
    original_name = row["guest_identity_original_name"]
    uploaded_at = row["guest_identity_uploaded_at"]
    uploaded_by = row["guest_identity_uploaded_by"]
    if (
        kind not in KINDS
        or content_type not in STORED_TYPES
        or not original_name
        or not uploaded_at
        or not uploaded_by
    ):
        return None
    return IdentityMetadata(
        kind=kind,
        note=row["guest_identity_note"],
        original_name=original_name,
        content_type=content_type,
        uploaded_at=uploaded_at,
        uploaded_by=uploaded_by,
    )


def load_guest_identity_file(
    connection: sqlite3.Connection, guest_stay_id: str
) -> tuple[bytes, str] | None:
    blob = connection.execute(
        """
        SELECT content
        FROM guest_stay_identity_documents
        WHERE guest_stay_id = ?
        """,
        (guest_stay_id,),
    ).fetchone()
    meta = load_guest_identity(connection, guest_stay_id)
    if blob is None or meta is None:
        return None
    content = blob["content"]
    if isinstance(content, memoryview):
        content = content.tobytes()
    return bytes(content), meta.content_type


def download_name(guest_stay_id: str, content_type: str) -> str:
    return f"guest-identity-{guest_stay_id}.{documents.extension_for(content_type)}"


def identity_file_response(content: bytes, content_type: str, guest_stay_id: str) -> Response:
    filename = download_name(guest_stay_id, content_type)
    return Response(
        content=content,
        media_type=content_type,
        headers={
            "Cache-Control": "private, no-store",
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )
