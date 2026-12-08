"""Guest-stay payment evidence kept as a blob in the hall database.

The server stores the bytes it was given. It does not convert them.
The type comes from the file header, not from the client's Content-Type.
Sniffing and the multipart size cap live in app.shared.documents.
"""

from __future__ import annotations

import sqlite3

from starlette.requests import Request

from app.shared import documents

MAX_EVIDENCE_BYTES = documents.MAX_UPLOAD_BYTES

_EMPTY = "Evidence file is empty."
_TRUNCATED = "Evidence file is incomplete."
_UNSUPPORTED = "Evidence must be a JPEG, PNG, or PDF."
_TOO_LARGE = "Evidence file must be at most 2 MiB."
_FIELD = "evidence"
_STORED_TYPES = {content_type for _magic, content_type, _ext in documents.ALLOWED_UPLOAD_TYPES}


async def read_limited_evidence(request: Request) -> tuple[bytes, str | None]:
    """File bytes and filename. 413 as soon as the body passes the limit."""
    return await documents.read_limited_multipart_file(
        request,
        field_name=_FIELD,
        empty=_EMPTY,
        too_large=_TOO_LARGE,
    )


def sniff_content_type(content: bytes) -> str:
    """Return the stored type, or raise 413, 415, or 422."""
    return documents.sniff_content_type(
        content,
        field=_FIELD,
        empty=_EMPTY,
        truncated=_TRUNCATED,
        unsupported=_UNSUPPORTED,
        too_large=_TOO_LARGE,
    )


def display_filename(filename: str | None) -> str:
    """A name for the screen. Path characters are removed. At most 255 characters."""
    return documents.display_filename(filename, fallback="evidence")


def save_evidence(
    connection: sqlite3.Connection,
    *,
    guest_stay_id: str,
    content: bytes,
    content_type: str,
    original_name: str,
    uploaded_by: str,
    now_text: str,
) -> None:
    """Upsert the blob and the stay metadata on the caller's transaction."""
    connection.execute(
        """
        INSERT INTO guest_stay_payment_evidence (guest_stay_id, content, size_bytes)
        VALUES (?, ?, ?)
        ON CONFLICT(guest_stay_id) DO UPDATE SET
          content = excluded.content,
          size_bytes = excluded.size_bytes
        """,
        (guest_stay_id, content, len(content)),
    )
    connection.execute(
        """
        UPDATE guest_stays
        SET
          payment_evidence_path = NULL,
          payment_evidence_original_name = ?,
          payment_evidence_content_type = ?,
          payment_evidence_uploaded_at = ?,
          payment_evidence_uploaded_by = ?,
          updated_at = ?
        WHERE id = ?
        """,
        (original_name, content_type, now_text, uploaded_by, now_text, guest_stay_id),
    )


def load_evidence_state(
    connection: sqlite3.Connection, guest_stay_id: str
) -> tuple[bool, tuple[bytes, str] | None]:
    """Return (stay_exists, (blob_bytes, content_type) | None) in one query."""
    row = connection.execute(
        """
        SELECT gs.id, gs.payment_evidence_content_type, ev.content
        FROM guest_stays AS gs
        LEFT JOIN guest_stay_payment_evidence AS ev
          ON ev.guest_stay_id = gs.id
        WHERE gs.id = ?
        """,
        (guest_stay_id,),
    ).fetchone()
    if row is None:
        return False, None
    content_type = row["payment_evidence_content_type"]
    if row["content"] is None or content_type not in _STORED_TYPES:
        return True, None
    return True, (documents.stored_bytes(row["content"]), content_type)


def load_evidence(
    connection: sqlite3.Connection, guest_stay_id: str
) -> tuple[bytes, str] | None:
    """Return the blob and the stored type. None when the blob row is missing."""
    _exists, loaded = load_evidence_state(connection, guest_stay_id)
    return loaded


def clear_evidence(connection: sqlite3.Connection, guest_stay_id: str) -> bool:
    cursor = connection.execute(
        "DELETE FROM guest_stay_payment_evidence WHERE guest_stay_id = ?",
        (guest_stay_id,),
    )
    return cursor.rowcount > 0


def download_name(guest_stay_id: str, content_type: str) -> str:
    return f"payment-evidence-{guest_stay_id}.{documents.extension_for(content_type)}"
