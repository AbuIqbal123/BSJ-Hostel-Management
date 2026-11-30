"""Hall-office SMS log and the guest-approval digest."""

from __future__ import annotations

import hashlib
import secrets
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from app.shared import clock
from app.shared.auth.routes import Account, ConnectionDep, current_user
from app.shared.config import get_settings
from app.shared.errors import ApiError
from app.shared.page import PageDep
from app.shared.sms import run_guest_digest
from app.staff.office.routes import OfficeDep
from app.staff.office.sms_records import list_sms_rows

router = APIRouter(prefix="/api/v1/admin", tags=["Hall office"])

NoticeType = Literal[
    "late_notice",
    "return_notice",
    "third_late",
    "permission_approved",
    "guest_digest",
]


class SmsMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    outing_id: str | None
    resident_id: str | None
    resident_name: str | None = None
    notice_type: NoticeType
    recipient_phone: str
    body: str
    status: Literal["sent", "failed"]
    created_at: str


class SmsPage(BaseModel):
    model_config = ConfigDict(extra="forbid")
    total: int
    limit: int
    offset: int
    items: list[SmsMessage]


@router.get("/sms", response_model=SmsPage)
def list_sms(
    _account: OfficeDep,
    connection: ConnectionDep,
    page: PageDep,
    q: Annotated[str | None, Query(max_length=80)] = None,
    notice_type: Annotated[NoticeType | None, Query()] = None,
    status: Annotated[Literal["sent", "failed"] | None, Query()] = None,
    from_day: Annotated[date | None, Query(alias="from")] = None,
    to_day: Annotated[date | None, Query(alias="to")] = None,
) -> SmsPage:
    total, rows = list_sms_rows(
        connection,
        q=q,
        notice_type=notice_type,
        status=status,
        from_day=from_day,
        to_day=to_day,
        limit=page.limit,
        offset=page.offset,
    )
    items = [
        SmsMessage(
            id=row["id"],
            outing_id=row["outing_id"],
            resident_id=row["resident_id"],
            resident_name=row["resident_name"],
            notice_type=row["notice_type"],
            recipient_phone=row["recipient_phone"],
            body=row["body"],
            status=row["status"],
            created_at=row["created_at"],
        )
        for row in rows
    ]
    return SmsPage(total=total, limit=page.limit, offset=page.offset, items=items)


def _digest_token_matches(presented: str) -> bool:
    expected = get_settings().sms_digest_token.strip()
    if not expected or not presented or any(character.isspace() for character in presented):
        return False
    return secrets.compare_digest(
        hashlib.sha256(presented.encode()).digest(),
        hashlib.sha256(expected.encode()).digest(),
    )


def digest_caller(
    request: Request,
    connection: ConnectionDep,
    authorization: Annotated[str | None, Header()] = None,
) -> Account | None:
    """Provost session, or the digest bearer when SMS_DIGEST_TOKEN is set."""
    presented = ""
    if authorization and authorization.lower().startswith("bearer "):
        presented = authorization.split(" ", 1)[1]
    if _digest_token_matches(presented):
        return None
    account = current_user(request, connection, authorization)
    if account.role != "provost":
        raise ApiError(403, "forbidden", "This account cannot do that.")
    return account


DigestDep = Annotated[Account | None, Depends(digest_caller)]


@router.post("/sms/guest-digest")
def post_guest_digest(caller: DigestDep, connection: ConnectionDep) -> Response:
    now_text = clock.format_instant(clock.utc_now())
    result = run_guest_digest(
        connection,
        now_text=now_text,
        actor_user_id=None if caller is None else caller.id,
    )
    if result is None:
        return Response(status_code=204)
    return JSONResponse(status_code=200, content=result)
