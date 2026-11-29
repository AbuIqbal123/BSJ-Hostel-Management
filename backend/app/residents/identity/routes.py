"""The signed-in resident uploads and reads her own identity document."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse, Response

from app.residents.home.routes import ResidentDep
from app.residents.identity.documents import (
    IdentityUpload,
    download_name,
    load_identity_file,
    load_identity_metadata,
    missing_document,
    read_identity_upload,
    save_identity_document,
)
from app.shared import clock, documents
from app.shared.auth.routes import ConnectionDep

router = APIRouter(prefix="/api/v1", tags=["Resident"])


def file_response(content: bytes, content_type: str, filename: str) -> Response:
    return Response(
        content=content,
        media_type=content_type,
        headers={
            "Cache-Control": "private, no-store",
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


def store_upload(
    connection,
    *,
    resident_user_id: str,
    upload: IdentityUpload,
    uploaded_by: str,
) -> JSONResponse:
    now_text = clock.format_instant(clock.utc_now())
    created = save_identity_document(
        connection,
        resident_user_id=resident_user_id,
        content=upload.content,
        content_type=upload.content_type,
        original_name=documents.display_filename(upload.filename, fallback="identity-document"),
        kind=upload.kind,
        note=upload.note,
        uploaded_by=uploaded_by,
        now_text=now_text,
    )
    meta = load_identity_metadata(connection, resident_user_id)
    assert meta is not None
    return JSONResponse(status_code=201 if created else 200, content=meta.as_dict())


@router.post("/me/identity-document")
async def upload_my_identity_document(
    upload: Annotated[IdentityUpload, Depends(read_identity_upload)],
    account: ResidentDep,
    connection: ConnectionDep,
) -> JSONResponse:
    return store_upload(
        connection,
        resident_user_id=account.id,
        upload=upload,
        uploaded_by=account.id,
    )


@router.get("/me/identity-document")
def read_my_identity_document(account: ResidentDep, connection: ConnectionDep) -> dict:
    meta = load_identity_metadata(connection, account.id)
    if meta is None:
        raise missing_document()
    return meta.as_dict()


@router.get("/me/identity-document/file")
def download_my_identity_document(account: ResidentDep, connection: ConnectionDep) -> Response:
    loaded = load_identity_file(connection, account.id)
    if loaded is None:
        raise missing_document()
    content, content_type = loaded
    return file_response(content, content_type, download_name(account.id, content_type))

