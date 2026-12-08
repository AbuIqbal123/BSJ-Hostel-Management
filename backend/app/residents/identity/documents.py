"""Resident identity document: one blob, and metadata on the resident row.

Lists read the resident row. They do not join the blob. Replacing the file
writes both again, so a second upload ends in the same shape as the first.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Literal

from starlette.requests import Request

from app.shared import documents
from app.shared.errors import ApiError

Kind = Literal["aadhaar", "student_id", "passport"]
ContentType = Literal["image/jpeg", "image/png", "application/pdf"]

KINDS = frozenset({"aadhaar", "student_id", "passport"})
NOTE_MAX = 200
STORED_TYPES = {content_type for _magic, content_type, _ext in documents.ALLOWED_UPLOAD_TYPES}

_FIELD = "document"
_EMPTY = "Choose an identity document."
_TRUNCATED = "Identity document is incomplete."
_UNSUPPORTED = "Identity document must be a JPEG, PNG, or PDF."
_TOO_LARGE = "Identity document must be at most 2 MiB."
_KIND = "Choose Aadhaar, a student ID, or a passport."
_NOTE = "Keep the note to 200 characters."
_MISSING = "No identity document is stored."


@dataclass(frozen=True)
class IdentityUpload:
    content: bytes
    filename: str | None
    kind: Kind
    note: str | None
    content_type: ContentType


@dataclass(frozen=True)
class IdentityMetadata:
    kind: Kind
    note: str | None
    original_name: str
    content_type: ContentType
    uploaded_at: str
    uploaded_by: str

    def as_dict(self) -> dict[str, str | None]:
        return {
            "kind": self.kind,
            "note": self.note,
            "original_name": self.original_name,
            "content_type": self.content_type,
            "uploaded_at": self.uploaded_at,
            "uploaded_by": self.uploaded_by,
        }


def _kind(value: str) -> Kind:
    if value not in KINDS:
        raise ApiError(422, "validation_error", _KIND, field="kind")
    return value  # type: ignore[return-value]


def _note(value: str) -> str | None:
    text = value.strip()
    if len(text) > NOTE_MAX:
        raise ApiError(422, "validation_error", _NOTE, field="note")
    return text or None


def _content_type(value: str) -> ContentType:
    if value not in STORED_TYPES:
        raise ApiError(415, "unsupported_media_type", _UNSUPPORTED, field=_FIELD)
    return value  # type: ignore[return-value]


async def read_identity_upload_with_fields(
    request: Request,
) -> tuple[IdentityUpload, dict[str, str]]:
    content, filename, texts = await documents.read_limited_multipart(
        request,
        field_name=_FIELD,
        empty=_EMPTY,
        too_large=_TOO_LARGE,
    )
    stored = documents.sniff_content_type(
        content,
        field=_FIELD,
        empty=_EMPTY,
        truncated=_TRUNCATED,
        unsupported=_UNSUPPORTED,
        too_large=_TOO_LARGE,
    )
    return (
        IdentityUpload(
            content=content,
            filename=filename,
            kind=_kind(texts.get("kind", "").strip()),
            note=_note(texts.get("note", "")),
            content_type=_content_type(stored),
        ),
        texts,
    )


async def read_identity_upload(request: Request) -> IdentityUpload:
    upload, _texts = await read_identity_upload_with_fields(request)
    return upload


def save_identity_document(
    connection: sqlite3.Connection,
    *,
    resident_user_id: str,
    content: bytes,
    content_type: str,
    original_name: str,
    kind: str,
    note: str | None,
    uploaded_by: str,
    now_text: str,
) -> bool:
    """Upsert the blob and the resident metadata. True when no blob was stored yet."""
    existed = (
        connection.execute(
            "SELECT 1 FROM resident_identity_documents WHERE resident_user_id = ?",
            (resident_user_id,),
        ).fetchone()
        is not None
    )
    connection.execute(
        """
        INSERT INTO resident_identity_documents (resident_user_id, content, size_bytes)
        VALUES (?, ?, ?)
        ON CONFLICT(resident_user_id) DO UPDATE SET
          content = excluded.content,
          size_bytes = excluded.size_bytes
        """,
        (resident_user_id, content, len(content)),
    )
    connection.execute(
        """
        UPDATE residents
        SET
          identity_document_kind = ?,
          identity_document_note = ?,
          identity_document_original_name = ?,
          identity_document_content_type = ?,
          identity_document_uploaded_at = ?,
          identity_document_uploaded_by = ?,
          updated_at = ?
        WHERE user_id = ?
        """,
        (
            kind,
            note,
            original_name,
            content_type,
            now_text,
            uploaded_by,
            now_text,
            resident_user_id,
        ),
    )
    return not existed


def load_identity_state(
    connection: sqlite3.Connection, resident_user_id: str
) -> tuple[bool, IdentityMetadata | None]:
    """Return (resident_exists, metadata_or_None) in one query."""
    row = connection.execute(
        """
        SELECT
          r.identity_document_kind,
          r.identity_document_note,
          r.identity_document_original_name,
          r.identity_document_content_type,
          r.identity_document_uploaded_at,
          r.identity_document_uploaded_by,
          d.resident_user_id AS blob_resident_id
        FROM residents AS r
        LEFT JOIN resident_identity_documents AS d
          ON d.resident_user_id = r.user_id
        WHERE r.user_id = ?
        """,
        (resident_user_id,),
    ).fetchone()
    if row is None:
        return False, None
    if row["blob_resident_id"] is None:
        return True, None
    return True, metadata_from_row(row, "identity_document_")


def load_identity_metadata(
    connection: sqlite3.Connection, resident_user_id: str
) -> IdentityMetadata | None:
    """Metadata when the blob row exists. None when the document is missing."""
    _exists, meta = load_identity_state(connection, resident_user_id)
    return meta


def metadata_from_row(row: sqlite3.Row | None, prefix: str) -> IdentityMetadata | None:
    """Read `<prefix>kind`, `note`, `original_name`, `content_type`, `uploaded_at`, `uploaded_by`.

    The resident row and the guest-stay row store the same six columns under
    different prefixes. A missing row or an incomplete set reads as no document.
    """
    if row is None:
        return None
    kind = row[f"{prefix}kind"]
    content_type = row[f"{prefix}content_type"]
    original_name = row[f"{prefix}original_name"]
    uploaded_at = row[f"{prefix}uploaded_at"]
    uploaded_by = row[f"{prefix}uploaded_by"]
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
        note=row[f"{prefix}note"],
        original_name=original_name,
        content_type=content_type,
        uploaded_at=uploaded_at,
        uploaded_by=uploaded_by,
    )


def load_identity_file_state(
    connection: sqlite3.Connection, resident_user_id: str
) -> tuple[bool, tuple[bytes, str] | None]:
    """Return (resident_exists, (content_bytes, content_type) | None) in one query."""
    row = connection.execute(
        """
        SELECT
          d.content,
          r.identity_document_kind,
          r.identity_document_note,
          r.identity_document_original_name,
          r.identity_document_content_type,
          r.identity_document_uploaded_at,
          r.identity_document_uploaded_by
        FROM residents AS r
        LEFT JOIN resident_identity_documents AS d
          ON d.resident_user_id = r.user_id
        WHERE r.user_id = ?
        """,
        (resident_user_id,),
    ).fetchone()
    if row is None:
        return False, None
    meta = metadata_from_row(row, "identity_document_") if row["content"] is not None else None
    if meta is None:
        return True, None
    return True, (documents.stored_bytes(row["content"]), meta.content_type)


def load_identity_file(
    connection: sqlite3.Connection, resident_user_id: str
) -> tuple[bytes, str] | None:
    _exists, loaded = load_identity_file_state(connection, resident_user_id)
    return loaded


def clear_identity_document(connection: sqlite3.Connection, resident_user_id: str) -> None:
    connection.execute(
        "DELETE FROM resident_identity_documents WHERE resident_user_id = ?",
        (resident_user_id,),
    )
    connection.execute(
        """
        UPDATE residents
        SET
          identity_document_kind = NULL,
          identity_document_note = NULL,
          identity_document_original_name = NULL,
          identity_document_content_type = NULL,
          identity_document_uploaded_at = NULL,
          identity_document_uploaded_by = NULL
        WHERE user_id = ?
        """,
        (resident_user_id,),
    )


def download_name(resident_user_id: str, content_type: str) -> str:
    return f"identity-document-{resident_user_id}.{documents.extension_for(content_type)}"


def missing_document() -> ApiError:
    return ApiError(404, "not_found", _MISSING)
