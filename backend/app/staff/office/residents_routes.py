"""Provost hall-office resident account routes."""

from __future__ import annotations

import json
import sqlite3
import uuid
from typing import Annotated, Literal, Self

from fastapi import APIRouter, BackgroundTasks, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.residents.departure import end_residency, leave_message
from app.residents.guests.decisions import refresh_pending_guest_approvals_for_room
from app.shared.page import PageDep
from app.shared import clock, push
from app.shared.audit import record_audit
from app.shared.auth.accounts import end_access, insert_user
from app.shared.auth.roles import can_suspend
from app.shared.auth.routes import ConnectionDep
from app.shared.db import INTEGRITY_ERRORS
from app.shared.errors import ApiError
from app.shared.push import PushJob
from app.staff.office.records import (
    HallPass,
    ResidentAccount,
    ResidentAccountPage,
    ResidentCreate,
    ResidentCreated,
    ResidentUpdate,
    list_resident_accounts,
    load_resident_account,
    new_hall_pass_token,
    room_exists,
    room_has_capacity,
    room_is_active,
)
from app.staff.office.routes import OfficeDep

router = APIRouter(prefix="/api/v1/admin", tags=["Hall office"])

_DUPLICATE = "Enrolment number already in use."
_ROOM_FULL = "This room already has as many residents as it has beds."
_ROOM_INACTIVE = "That room is not in use."
_NOT_CLEARABLE = {
    "room_id",
    "guardian_name",
    "guardian_phone",
    "status",
}
_PROVOST_ONLY = "This account cannot do that."
_OFFBOARD_CAP = 100


class OffboardRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    resident_ids: list[Annotated[str, Field(min_length=1, max_length=80)]] = Field(
        min_length=1,
        max_length=_OFFBOARD_CAP,
    )


class OffboardResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    outcome: Literal["ok", "refused"]
    code: Literal["account_in_use", "not_found"] | None = None
    message: str | None = None

    @model_validator(mode="after")
    def _reason_matches_outcome(self) -> Self:
        refused = self.code is not None or self.message is not None
        if self.outcome == "ok" and refused:
            raise ValueError("An offboard that succeeded has no refusal.")
        if self.outcome == "refused" and (self.code is None or self.message is None):
            raise ValueError("A refused offboard names a code and a message.")
        return self


class OffboardBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    results: list[OffboardResult]


def _require_provost(role: str) -> None:
    if not can_suspend(role):
        raise ApiError(403, "forbidden", _PROVOST_ONLY)


def _offboard_result(
    connection: sqlite3.Connection,
    resident_id: str,
    actor_id: str,
    push_jobs: list[PushJob],
) -> OffboardResult:
    refusal = end_residency(
        connection,
        resident_id,
        actor_user_id=actor_id,
        kind="provost",
        push_jobs=push_jobs,
    )
    if refusal is None:
        return OffboardResult(id=resident_id, outcome="ok")
    return OffboardResult(
        id=resident_id,
        outcome="refused",
        code=refusal.code,
        message=leave_message("provost", refusal),
    )


@router.get("/residents", response_model=ResidentAccountPage)
def admin_list_residents(
    _account: OfficeDep,
    connection: ConnectionDep,
    page: PageDep,
    q: Annotated[str | None, Query(max_length=80)] = None,
) -> ResidentAccountPage:
    limit = page.limit
    offset = page.offset
    return list_resident_accounts(connection, q=q, limit=limit, offset=offset)


@router.post("/residents", response_model=ResidentCreated, status_code=201)
def admin_create_resident(
    body: ResidentCreate,
    account: OfficeDep,
    connection: ConnectionDep,
) -> ResidentCreated:
    full_name = body.full_name.strip()
    enrolment = body.enrolment_number.strip()
    guardian_name = body.guardian_name.strip()
    course = None if body.course is None else body.course.strip() or None
    if not full_name or not enrolment or not guardian_name:
        raise ApiError(422, "validation_error", "Required fields are missing.")
    if not room_exists(connection, body.room_id):
        raise ApiError(404, "not_found", "That record was not found.")
    if not room_is_active(connection, body.room_id):
        raise ApiError(409, "room_inactive", _ROOM_INACTIVE)
    if not room_has_capacity(connection, body.room_id):
        raise ApiError(422, "validation_error", _ROOM_FULL)

    user_id = str(uuid.uuid4())
    qr_payload = new_hall_pass_token()
    now_text = clock.format_instant(clock.utc_now())
    try:
        insert_user(
            connection,
            user_id=user_id,
            role="resident",
            username=enrolment,
            full_name=full_name,
            password=body.temporary_password,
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
                qr_payload,
                now_text,
                now_text,
            ),
        )
    except INTEGRITY_ERRORS as exc:
        message = str(exc).lower()
        if "unique" in message:
            raise ApiError(409, "duplicate_username", _DUPLICATE) from exc
        if "beds" in message:
            raise ApiError(422, "validation_error", _ROOM_FULL) from exc
        raise

    record_audit(
        connection,
        now_text,
        account.id,
        "resident.created",
        "resident",
        user_id,
        f"{account.full_name} created resident {full_name}.",
    )
    created = load_resident_account(connection, user_id)
    assert created is not None
    return ResidentCreated(
        account=created,
        hall_pass=HallPass(
            qr_payload=qr_payload,
            full_name=created.full_name,
            room_label=created.room_label,
        ),
    )


@router.post(
    "/residents/offboard",
    response_model=OffboardBatch,
    response_model_exclude_none=True,
)
def admin_offboard_residents(
    body: OffboardRequest,
    account: OfficeDep,
    connection: ConnectionDep,
    background_tasks: BackgroundTasks,
) -> OffboardBatch:
    _require_provost(account.role)
    jobs: list[PushJob] = []
    results = [
        _offboard_result(connection, resident_id, account.id, jobs)
        for resident_id in body.resident_ids
    ]
    background_tasks.add_task(push.dispatch, jobs)
    return OffboardBatch(results=results)


@router.post(
    "/residents/{resident_id}/offboard",
    response_model=OffboardResult,
    response_model_exclude_none=True,
)
def admin_offboard_resident(
    resident_id: str,
    account: OfficeDep,
    connection: ConnectionDep,
    background_tasks: BackgroundTasks,
) -> OffboardResult:
    _require_provost(account.role)
    jobs: list[PushJob] = []
    refusal = end_residency(
        connection,
        resident_id,
        actor_user_id=account.id,
        kind="provost",
        push_jobs=jobs,
    )
    if refusal is not None:
        status = 404 if refusal.code == "not_found" else 409
        raise ApiError(status, refusal.code, leave_message("provost", refusal))
    background_tasks.add_task(push.dispatch, jobs)
    return OffboardResult(id=resident_id, outcome="ok")


@router.get("/residents/{resident_id}", response_model=ResidentAccount)
def admin_get_resident(
    resident_id: str,
    _account: OfficeDep,
    connection: ConnectionDep,
) -> ResidentAccount:
    resident = load_resident_account(connection, resident_id)
    if resident is None:
        raise ApiError(404, "not_found", "That record was not found.")
    return resident


@router.patch("/residents/{resident_id}", response_model=ResidentAccount)
def admin_update_resident(
    resident_id: str,
    body: ResidentUpdate,
    account: OfficeDep,
    connection: ConnectionDep,
    background_tasks: BackgroundTasks,
) -> ResidentAccount:
    current = load_resident_account(connection, resident_id)
    if current is None:
        raise ApiError(404, "not_found", "That record was not found.")

    changes: dict[str, object] = {}
    for field_name in body.model_fields_set:
        value = getattr(body, field_name)
        if field_name in _NOT_CLEARABLE and value is None:
            raise ApiError(
                422,
                "validation_error",
                f"{field_name.replace('_', ' ').capitalize()} is required.",
                field=field_name,
            )
        if field_name == "guardian_name":
            assert isinstance(value, str)
            value = value.strip()
            if not value:
                raise ApiError(
                    422,
                    "validation_error",
                    "Guardian name is required.",
                    field=field_name,
                )
        if getattr(current, field_name) != value:
            changes[field_name] = value

    if "status" in body.model_fields_set and not can_suspend(account.role):
        raise ApiError(403, "forbidden", "This account cannot do that.")
    if not changes:
        return current

    if "room_id" in changes:
        room_id = str(changes["room_id"])
        if not room_exists(connection, room_id):
            raise ApiError(404, "not_found", "That record was not found.")
        if not room_is_active(connection, room_id):
            raise ApiError(409, "room_inactive", _ROOM_INACTIVE)
        if not room_has_capacity(connection, room_id, excluding_user_id=resident_id):
            raise ApiError(422, "validation_error", _ROOM_FULL)

    now_text = clock.format_instant(clock.utc_now())
    left_room_id = current.room_id if "room_id" in changes else None
    user_sets: list[str] = []
    user_values: list[object] = []
    resident_sets: list[str] = []
    resident_values: list[object] = []

    if "status" in changes:
        user_sets.append("status = ?")
        user_values.append(changes["status"])
    if "room_id" in changes:
        resident_sets.append("room_id = ?")
        resident_values.append(changes["room_id"])
    if "guardian_name" in changes:
        resident_sets.append("guardian_name = ?")
        resident_values.append(changes["guardian_name"])
    if "guardian_phone" in changes:
        resident_sets.append("guardian_phone = ?")
        resident_values.append(changes["guardian_phone"])
    if "phone" in changes:
        resident_sets.append("phone = ?")
        resident_values.append(changes["phone"])

    try:
        if user_sets:
            user_sets.append("updated_at = ?")
            user_values.append(now_text)
            connection.execute(
                f"UPDATE users SET {', '.join(user_sets)} WHERE id = ?",
                (*user_values, resident_id),
            )
        if resident_sets:
            resident_sets.append("updated_at = ?")
            resident_values.append(now_text)
            connection.execute(
                f"UPDATE residents SET {', '.join(resident_sets)} WHERE user_id = ?",
                (*resident_values, resident_id),
            )
    except INTEGRITY_ERRORS as exc:
        message = str(exc).lower()
        if "beds" in message:
            raise ApiError(422, "validation_error", _ROOM_FULL) from exc
        raise

    if left_room_id is not None:
        jobs = refresh_pending_guest_approvals_for_room(
            connection,
            room_id=left_room_id,
            now_text=now_text,
            trigger_actor_user_id=account.id,
            trigger_reason="a roommate was offboarded or moved out of the room",
        )
        new_room_id = changes.get("room_id")
        if isinstance(new_room_id, str) and new_room_id != left_room_id:
            jobs.extend(
                refresh_pending_guest_approvals_for_room(
                    connection,
                    room_id=new_room_id,
                    now_text=now_text,
                    trigger_actor_user_id=account.id,
                    trigger_reason="the host moved to a new room",
                )
            )
        background_tasks.add_task(push.dispatch, jobs)

    new_status = changes.get("status")
    if new_status == "suspended" and current.status != "suspended":
        end_access(connection, resident_id, now_text)
        action = "resident.suspended"
        summary = f"{account.full_name} suspended resident {current.full_name}."
    elif new_status == "active" and current.status == "suspended":
        action = "resident.reinstated"
        summary = f"{account.full_name} reinstated resident {current.full_name}."
    else:
        action = "resident.updated"
        summary = f"{account.full_name} updated resident {current.full_name}."

    detail = json.dumps(
        {
            "before": {key: getattr(current, key) for key in changes},
            "after": changes,
        },
        sort_keys=True,
    )
    record_audit(
        connection,
        now_text,
        account.id,
        action,
        "resident",
        resident_id,
        summary,
        detail,
    )
    updated = load_resident_account(connection, resident_id)
    assert updated is not None
    return updated


@router.post("/residents/{resident_id}/hall-pass/reissue", response_model=HallPass)
def reissue_hall_pass(
    resident_id: str,
    account: OfficeDep,
    connection: ConnectionDep,
) -> HallPass:
    current = load_resident_account(connection, resident_id)
    if current is None:
        raise ApiError(404, "not_found", "That record was not found.")
    qr_payload = new_hall_pass_token()
    now_text = clock.format_instant(clock.utc_now())
    connection.execute(
        """
        UPDATE residents
        SET qr_token = ?, updated_at = ?
        WHERE user_id = ?
        """,
        (qr_payload, now_text, resident_id),
    )
    record_audit(
        connection,
        now_text,
        account.id,
        "hall_pass.reissued",
        "hall_pass",
        resident_id,
        f"{account.full_name} reissued the hall pass for {current.full_name}.",
    )
    return HallPass(
        qr_payload=qr_payload,
        full_name=current.full_name,
        room_label=current.room_label,
    )
