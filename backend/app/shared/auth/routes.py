"""Sign-in, refresh, sign-out, the current account, and a password change."""

from __future__ import annotations

import secrets
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, Request, Response
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.residents.identity.documents import (
    read_identity_upload_with_fields,
    save_identity_document,
)
from app.shared import clock, documents
from app.shared.config import get_settings
from app.shared.audit import record_audit
from app.shared.db import INTEGRITY_ERRORS, get_connection
from app.shared.errors import ApiError
from app.shared.auth.accounts import insert_user, revoke_live_sessions, set_password
from app.shared.auth.identity_gate import refuse_without_identity_document
from app.shared.auth.roles import RESIDENT, Role
from app.shared.auth.rate_limit import (
    client_key,
    login_limiter,
    options_limiter,
    refresh_limiter,
    username_key,
    username_login_limiter,
)
from app.staff.office.records import new_hall_pass_token, room_has_capacity

_DEFAULT_ROOM_HAS_CAPACITY = room_has_capacity
from app.shared.auth.password_rules import IndianMobile, StrongPassword
from app.shared.auth.security import (
    ACCESS_TOKEN_SECONDS,
    REFRESH_TOKEN_DAYS,
    access_subject,
    bearer_token,
    consume_unknown_password,
    hash_refresh_secret,
    issue_access_token,
    password_matches,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])

RESIDENT_BLOCK_CODES = ("A", "B", "C", "D")

_BAD_CREDENTIALS = "Username or password is wrong."

ConnectionDep = Annotated[sqlite3.Connection, Depends(get_connection)]
_SIGN_IN_AGAIN = "Sign in again."


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=200)


class RefreshRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    refresh_token: str


class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    current_password: str = Field(min_length=1, max_length=200)
    new_password: StrongPassword


class UserSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    role: Role
    full_name: str
    username: str
    status: Literal["active", "suspended"]


class ResidentSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enrolment_number: str
    course: str | None
    room_label: str
    block_name: str
    presence: Literal["inside", "outside"]


class StaffSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")
    job_title: str


class CurrentUser(UserSummary):
    resident: ResidentSummary | None
    staff: StaffSummary | None


class TokenResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    access_token: str
    token_type: Literal["bearer"]
    expires_in: int
    refresh_token: str
    user: UserSummary


@dataclass(frozen=True)
class Account:
    id: str
    role: Role
    username: str
    full_name: str
    status: str
    password_hash: str
    token_version: int
    job_title: str | None
    enrolment_number: str | None
    course: str | None
    presence: str | None
    room_label: str | None
    block_name: str | None
    has_identity_document: bool = False
    qr_token: str | None = None
    notifications_read_at: str | None = None

    def summary(self) -> UserSummary:
        return UserSummary.model_validate(
            {
                "id": self.id,
                "role": self.role,
                "full_name": self.full_name,
                "username": self.username,
                "status": self.status,
            }
        )


def _account_from_row(row: sqlite3.Row) -> Account:
    return Account(
        id=row["id"],
        role=row["role"],
        username=row["username"],
        full_name=row["full_name"],
        status=row["status"],
        password_hash=row["password_hash"],
        token_version=int(row["token_version"]),
        job_title=row["job_title"],
        enrolment_number=row["enrolment_number"],
        course=row["course"],
        presence=row["presence"],
        room_label=row["room_label"],
        block_name=row["block_name"],
        has_identity_document=bool(row["has_identity_document"]),
        qr_token=row["qr_token"],
        notifications_read_at=row["notifications_read_at"],
    )


_ACCOUNT_SELECT = """
SELECT
  users.id,
  users.role,
  users.username,
  users.full_name,
  users.status,
  users.password_hash,
  users.token_version,
  staff.job_title,
  residents.enrolment_number,
  residents.course,
  residents.presence,
  residents.qr_token,
  rooms.label AS room_label,
  blocks.name AS block_name,
  COALESCE(staff.notifications_read_at, users.created_at) AS notifications_read_at,
  EXISTS (
    SELECT 1 FROM resident_identity_documents
    WHERE resident_user_id = users.id
  ) AS has_identity_document
FROM users
LEFT JOIN staff ON staff.user_id = users.id
LEFT JOIN residents ON residents.user_id = users.id
LEFT JOIN rooms ON rooms.id = residents.room_id
LEFT JOIN blocks ON blocks.id = rooms.block_id
"""


def _load_account(connection: sqlite3.Connection, user_id: str) -> Account | None:
    row = connection.execute(
        f"{_ACCOUNT_SELECT} WHERE users.id = ?",
        (user_id,),
    ).fetchone()
    if row is None:
        return None
    return _account_from_row(row)


def current_user(
    request: Request,
    connection: ConnectionDep,
    authorization: Annotated[str | None, Header()] = None,
) -> Account:
    subject, token_version = access_subject(bearer_token(authorization))
    account = _load_account(connection, subject)
    if account is None or account.status != "active":
        raise ApiError(401, "unauthenticated", _SIGN_IN_AGAIN)
    if token_version != account.token_version:
        raise ApiError(401, "unauthenticated", _SIGN_IN_AGAIN)
    refuse_without_identity_document(
        connection,
        role=account.role,
        user_id=account.id,
        method=request.method,
        path=request.url.path,
        has_identity_document=account.has_identity_document,
    )
    return account


AccountDep = Annotated[Account, Depends(current_user)]


def _record(connection: sqlite3.Connection, when: str, account: Account, action: str, summary: str) -> None:
    record_audit(connection, when, account.id, action, "person", account.id, summary)


def _start_session(connection: sqlite3.Connection, account: Account, now: datetime) -> TokenResponse:
    secret = secrets.token_urlsafe(32)
    created = clock.format_instant(now)
    expires = clock.format_instant(now + timedelta(days=REFRESH_TOKEN_DAYS))
    connection.execute(
        """
        INSERT INTO sessions (id, user_id, token_hash, expires_at, revoked_at, created_at)
        VALUES (?, ?, ?, ?, NULL, ?)
        """,
        (
            str(uuid.uuid4()),
            account.id,
            hash_refresh_secret(secret),
            expires,
            created,
        ),
    )
    return TokenResponse(
        access_token=issue_access_token(account.id, now, account.token_version),
        token_type="bearer",
        expires_in=ACCESS_TOKEN_SECONDS,
        refresh_token=secret,
        user=account.summary(),
    )


@router.post("/login")
def login(body: LoginRequest, request: Request, connection: ConnectionDep) -> TokenResponse:
    login_limiter.check(client_key(request.client.host if request.client else None))
    name = username_key(body.username)
    if username_login_limiter.blocked(name):
        raise ApiError(429, "rate_limited", "Too many attempts. Try again shortly.")
    row = connection.execute(
        f"{_ACCOUNT_SELECT} WHERE users.username = ? COLLATE NOCASE",
        (body.username,),
    ).fetchone()
    if row is None:
        consume_unknown_password(body.password)
        username_login_limiter.record(name)
        raise ApiError(401, "unauthenticated", _BAD_CREDENTIALS)
    account = _account_from_row(row)
    if not password_matches(account.password_hash, body.password):
        username_login_limiter.record(name)
        raise ApiError(401, "unauthenticated", _BAD_CREDENTIALS)
    if account.status != "active":
        raise ApiError(
        401,
        "unauthenticated",
        "This account is suspended. Please contact the Hall Office.",
    )
    now = clock.utc_now()
    stamp = clock.format_instant(now)
    connection.execute(
        """
        UPDATE users
        SET last_login_at = ?, updated_at = ?
        WHERE id = ?
        """,
        (stamp, stamp, account.id),
    )
    _record(connection, stamp, account, "auth.login", f"{account.full_name} signed in.")
    return _start_session(connection, account, now)


@router.post("/refresh")
def refresh(body: RefreshRequest, request: Request, connection: ConnectionDep) -> TokenResponse:
    refresh_limiter.check(client_key(request.client.host if request.client else None))
    row = connection.execute(
        """
        SELECT
          sessions.id AS session_id,
          sessions.expires_at,
          sessions.revoked_at,
          users.id,
          users.role,
          users.username,
          users.full_name,
          users.status,
          users.password_hash,
          users.token_version,
          staff.job_title,
          residents.enrolment_number,
          residents.course,
          residents.presence,
          residents.qr_token,
          rooms.label AS room_label,
          blocks.name AS block_name,
          COALESCE(staff.notifications_read_at, users.created_at) AS notifications_read_at,
          0 AS has_identity_document
        FROM sessions
        LEFT JOIN users ON users.id = sessions.user_id
        LEFT JOIN staff ON staff.user_id = users.id
        LEFT JOIN residents ON residents.user_id = users.id
        LEFT JOIN rooms ON rooms.id = residents.room_id
        LEFT JOIN blocks ON blocks.id = rooms.block_id
        WHERE sessions.token_hash = ?
        """,
        (hash_refresh_secret(body.refresh_token),),
    ).fetchone()
    now = clock.utc_now()
    stamp = clock.format_instant(now)
    if row is None or row["revoked_at"] is not None or row["expires_at"] <= stamp:
        raise ApiError(401, "unauthenticated", _SIGN_IN_AGAIN)
    if row["id"] is None or row["status"] != "active":
        raise ApiError(401, "unauthenticated", _SIGN_IN_AGAIN)
    account = _account_from_row(row)
    revoked = connection.execute(
        """
        UPDATE sessions
        SET revoked_at = ?
        WHERE id = ? AND revoked_at IS NULL
        """,
        (stamp, row["session_id"]),
    )
    if revoked.rowcount != 1:
        raise ApiError(401, "unauthenticated", _SIGN_IN_AGAIN)
    return _start_session(connection, account, now)


@router.post("/logout", status_code=204)
def logout(account: AccountDep, connection: ConnectionDep) -> Response:
    stamp = clock.format_instant(clock.utc_now())
    revoke_live_sessions(connection, account.id, stamp)
    _record(connection, stamp, account, "auth.logout", f"{account.full_name} signed out.")
    return Response(status_code=204)


@router.get("/me")
def me(account: AccountDep) -> CurrentUser:
    body = account.summary().model_dump()
    if account.role in RESIDENT:
        body["resident"] = {
            "enrolment_number": account.enrolment_number,
            "course": account.course,
            "room_label": account.room_label,
            "block_name": account.block_name,
            "presence": account.presence,
        }
        body["staff"] = None
    else:
        body["resident"] = None
        body["staff"] = {"job_title": account.job_title}
    return CurrentUser.model_validate(body)


@router.post("/change-password", status_code=204)
def change_password(
    body: ChangePasswordRequest,
    account: AccountDep,
    connection: ConnectionDep,
) -> Response:
    if not password_matches(account.password_hash, body.current_password):
        raise ApiError(401, "unauthenticated", "The current password is wrong.")
    stamp = clock.format_instant(clock.utc_now())
    set_password(connection, account.id, body.new_password, stamp)
    return Response(status_code=204)


_ONBOARD_READY = "Your account is ready. Sign in with your enrolment number and password."
_ONBOARD_CLOSED = "Ask the hall office to create your account."


def _refuse_when_onboard_closed() -> None:
    if not get_settings().onboard_enabled:
        raise ApiError(403, "onboard_closed", _ONBOARD_CLOSED)


_ROOM_BLOCK = "That room is not in the selected block."
_ROOM_INACTIVE = "That room is not in use."
_ROOM_FULL = "This room already has as many residents as it has beds."
_ENROLMENT_TAKEN = "That enrolment number is already an account."


class ResidentOnboardRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    full_name: str = Field(min_length=1, max_length=120)
    enrolment_number: str = Field(min_length=1, max_length=40)
    password: StrongPassword
    course: str | None = Field(default=None, max_length=120)
    phone: IndianMobile
    block_id: str
    room_id: str
    guardian_name: str = Field(min_length=1, max_length=120)
    guardian_phone: IndianMobile


class ResidentOnboardResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enrolment_number: str
    status: Literal["active"]
    message: str


_ONBOARD_FIELDS = (
    "full_name",
    "enrolment_number",
    "password",
    "course",
    "phone",
    "block_id",
    "room_id",
    "guardian_name",
    "guardian_phone",
)


def _onboard_body(fields: dict[str, str]) -> ResidentOnboardRequest:
    """The account fields from the signup form, shaped like the old JSON body."""
    try:
        return ResidentOnboardRequest.model_validate(
            {key: fields[key] for key in _ONBOARD_FIELDS if key in fields}
        )
    except ValidationError as exc:
        raise RequestValidationError(exc.errors()) from exc


@router.post("/onboard", status_code=201)
async def onboard_resident(
    request: Request,
    connection: ConnectionDep,
) -> ResidentOnboardResponse:
    login_limiter.check(client_key(request.client.host if request.client else None))
    _refuse_when_onboard_closed()
    upload, fields = await read_identity_upload_with_fields(request)
    if upload.kind != "student_id":
        raise ApiError(
            422,
            "validation_error",
            "Signup accepts a student ID only.",
            field="kind",
        )
    body = _onboard_body(fields)
    full_name = body.full_name.strip()
    enrolment = body.enrolment_number.strip()
    guardian_name = body.guardian_name.strip()
    course = None if body.course is None else body.course.strip() or None
    if not full_name or not enrolment or not guardian_name:
        raise ApiError(422, "validation_error", "Required fields are missing.")
    room = connection.execute(
        """
        SELECT
          rooms.block_id,
          rooms.is_active,
          rooms.bed_count AS beds,
          (SELECT COUNT(*) FROM residents WHERE room_id = rooms.id) AS taken
        FROM rooms
        WHERE rooms.id = ?
        """,
        (body.room_id,),
    ).fetchone()
    if room is None or room["block_id"] != body.block_id:
        raise ApiError(422, "validation_error", _ROOM_BLOCK, field="room_id")
    if int(room["is_active"]) != 1:
        raise ApiError(422, "validation_error", _ROOM_INACTIVE, field="room_id")
    has_capacity = (
        int(room["taken"]) < int(room["beds"])
        if room_has_capacity is _DEFAULT_ROOM_HAS_CAPACITY
        else room_has_capacity(connection, body.room_id)
    )
    if not has_capacity:
        raise ApiError(422, "validation_error", _ROOM_FULL, field="room_id")

    user_id = str(uuid.uuid4())
    now_text = clock.format_instant(clock.utc_now())
    try:
        insert_user(
            connection,
            user_id=user_id,
            role="resident",
            username=enrolment,
            full_name=full_name,
            password=body.password,
            when=now_text,
        )
        connection.execute(
            """
            INSERT INTO residents (
              user_id, enrolment_number, course, room_id, phone, guardian_name, guardian_phone,
              qr_token, presence, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'inside', ?, ?)
            """,
            (
                user_id,
                enrolment,
                course,
                body.room_id,
                body.phone,
                guardian_name,
                body.guardian_phone,
                new_hall_pass_token(),
                now_text,
                now_text,
            ),
        )
    except INTEGRITY_ERRORS as exc:
        message = str(exc).lower()
        if "unique" in message:
            raise ApiError(
                422,
                "validation_error",
                _ENROLMENT_TAKEN,
                field="enrolment_number",
            ) from exc
        if "beds" in message:
            raise ApiError(422, "validation_error", _ROOM_FULL, field="room_id") from exc
        raise
    save_identity_document(
        connection,
        resident_user_id=user_id,
        content=upload.content,
        content_type=upload.content_type,
        original_name=documents.display_filename(
            upload.filename, fallback="identity-document"
        ),
        kind=upload.kind,
        note=upload.note,
        uploaded_by=user_id,
        now_text=now_text,
    )
    record_audit(
        connection,
        now_text,
        user_id,
        "auth.onboard",
        "person",
        user_id,
        f"{full_name} created her account.",
    )
    return ResidentOnboardResponse(
        enrolment_number=enrolment,
        status="active",
        message=_ONBOARD_READY,
    )


class OnboardRoomOption(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    label: str


class OnboardBlockOption(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    name: str
    rooms: list[OnboardRoomOption]


class EnrolmentCheck(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enrolment_number: str = Field(min_length=1, max_length=40)


@router.post("/onboard/enrolment", status_code=204)
def check_enrolment(
    body: EnrolmentCheck,
    request: Request,
    connection: ConnectionDep,
) -> Response:
    login_limiter.check(client_key(request.client.host if request.client else None))
    _refuse_when_onboard_closed()
    enrolment = body.enrolment_number.strip()
    if not enrolment:
        raise ApiError(422, "validation_error", "Enter your enrolment number.", field="enrolment_number")
    taken = connection.execute(
        "SELECT 1 FROM users WHERE username = ? COLLATE NOCASE",
        (enrolment,),
    ).fetchone()
    if taken is not None:
        raise ApiError(422, "validation_error", _ENROLMENT_TAKEN, field="enrolment_number")
    return Response(status_code=204)


@router.get("/onboard/options")
def onboard_options(request: Request, connection: ConnectionDep) -> list[OnboardBlockOption]:
    options_limiter.check(client_key(request.client.host if request.client else None))
    _refuse_when_onboard_closed()
    placeholders = ", ".join("?" for _ in RESIDENT_BLOCK_CODES)
    # One query for every resident block and its room occupancy.
    rows = connection.execute(
        f"""
        SELECT
          blocks.id AS block_id,
          blocks.code AS block_code,
          blocks.name AS block_name,
          rooms.id AS room_id,
          rooms.label AS room_label,
          rooms.bed_count AS beds,
          COUNT(residents.user_id) AS taken
        FROM blocks
        LEFT JOIN rooms
          ON rooms.block_id = blocks.id
         AND rooms.is_active = 1
        LEFT JOIN residents ON residents.room_id = rooms.id
        WHERE blocks.code IN ({placeholders})
        GROUP BY
          blocks.id, blocks.code, blocks.name,
          rooms.id, rooms.label, rooms.bed_count, rooms.number
        ORDER BY blocks.code, CAST(rooms.number AS INTEGER), rooms.number
        """,
        RESIDENT_BLOCK_CODES,
    ).fetchall()
    # Same check as signup. A 2-bed room with one resident still has a bed.
    blocks_by_id: dict[str, OnboardBlockOption] = {}
    for row in rows:
        block_id = row["block_id"]
        block_opt = blocks_by_id.get(block_id)
        if block_opt is None:
            block_opt = OnboardBlockOption(id=block_id, name=row["block_name"], rooms=[])
            blocks_by_id[block_id] = block_opt
        if row["room_id"] is not None and int(row["taken"]) < int(row["beds"]):
            block_opt.rooms.append(
                OnboardRoomOption(id=row["room_id"], label=row["room_label"])
            )
    return list(blocks_by_id.values())
