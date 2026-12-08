"""Warden or provost stores and reads a resident's identity document."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse, Response

from app.residents.identity.documents import (
    IdentityUpload,
    download_name,
    load_identity_file_state,
    load_identity_state,
    missing_document,
    read_identity_upload,
)
from app.residents.identity.routes import store_upload
from app.shared import documents
from app.shared.auth.routes import ConnectionDep
from app.shared.errors import ApiError
from app.staff.office.routes import OfficeDep

router = APIRouter(prefix="/api/v1/admin", tags=["Hall office"])

_NOT_FOUND = "That record was not found."


def _require_resident(connection, resident_id: str) -> None:
    row = connection.execute(
        "SELECT 1 FROM residents WHERE user_id = ?",
        (resident_id,),
    ).fetchone()
    if row is None:
        raise ApiError(404, "not_found", _NOT_FOUND)


@router.post("/residents/{resident_id}/identity-document")
async def upload_resident_identity_document(
    resident_id: str,
    upload: Annotated[IdentityUpload, Depends(read_identity_upload)],
    account: OfficeDep,
    connection: ConnectionDep,
) -> JSONResponse:
    _require_resident(connection, resident_id)
    return store_upload(
        connection,
        resident_user_id=resident_id,
        upload=upload,
        uploaded_by=account.id,
    )


@router.get("/residents/{resident_id}/identity-document")
def read_resident_identity_document(
    resident_id: str,
    _account: OfficeDep,
    connection: ConnectionDep,
) -> dict:
    exists, meta = load_identity_state(connection, resident_id)
    if not exists:
        raise ApiError(404, "not_found", _NOT_FOUND)
    if meta is None:
        raise missing_document()
    return meta.as_dict()


@router.get("/residents/{resident_id}/identity-document/file")
def download_resident_identity_document(
    resident_id: str,
    _account: OfficeDep,
    connection: ConnectionDep,
) -> Response:
    exists, loaded = load_identity_file_state(connection, resident_id)
    if not exists:
        raise ApiError(404, "not_found", _NOT_FOUND)
    if loaded is None:
        raise missing_document()
    content, content_type = loaded
    return documents.attachment_response(
        content, content_type, download_name(resident_id, content_type)
    )
