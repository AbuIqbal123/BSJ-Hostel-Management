"""Hall-office resident account routes."""

from __future__ import annotations

import json
import sqlite3
from typing import Annotated, Literal, Self

from fastapi import APIRouter, BackgroundTasks, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.residents.departure import end_residencies_batch, end_residency, leave_message
from app.residents.guests.decisions import refresh_pending_guest_approvals_for_room
from app.shared.page import PageDep
from app.shared import clock, push
from app.shared.audit import record_audit
from app.shared.auth.accounts import revoke_live_sessions
from app.shared.auth.roles import can_suspend
from app.shared.auth.routes import ConnectionDep
from app.shared.db import INTEGRITY_ERRORS
from app.shared.errors import ApiError
from app.shared.push import PushJob
from app.staff.office.records import (
    HallPass,
    ResidentAccount,
    ResidentAccountPage,
    ResidentUpdate,
    list_resident_accounts,
    load_resident_account,
    new_hall_pass_token,
)
from app.staff.office.routes import OfficeDep

router = APIRouter(prefix="/api/v1/admin", tags=["Hall office"])

_ROOM_FULL = "This room already has as many residents as it has beds."
_ROOM_INACTIVE = "That room is not in use."
_NOT_CLEARABLE = {
    "room_id",
    "phone",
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
    *,
    actor_name: str | None = None,
) -> OffboardResult:
    refusal = end_residency(
        connection,
        resident_id,
        actor_user_id=actor_id,
        kind="provost",
        actor_name=actor_name,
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
    if len(body.resident_ids) == 1:
        results = [
            _offboard_result(
                connection,
                body.resident_ids[0],
                account.id,
                jobs,
                actor_name=account.full_name,
            )
        ]
    else:
        outcomes = end_residencies_batch(
            connection,
            body.resident_ids,
            actor_user_id=account.id,
            actor_name=account.full_name,
            push_jobs=jobs,
        )
        results = [
            OffboardResult(id=resident_id, outcome="ok")
            if refusal is None
            else OffboardResult(
                id=resident_id,
                outcome="refused",
                code=refusal.code,
                message=leave_message("provost", refusal),
            )
            for resident_id, refusal in outcomes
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
        actor_name=account.full_name,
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

    new_room_label: str | None = None
    if "room_id" in changes:
        room_id = str(changes["room_id"])
        room_row = connection.execute(
            """
            SELECT
              rooms.is_active,
              rooms.bed_count,
              rooms.label,
              (
                SELECT COUNT(*) FROM residents
                WHERE room_id = rooms.id AND user_id IS NOT ?
              ) AS taken
            FROM rooms
            WHERE rooms.id = ?
            """,
            (resident_id, room_id),
        ).fetchone()
        if room_row is None:
            raise ApiError(404, "not_found", "That record was not found.")
        if int(room_row["is_active"]) != 1:
            raise ApiError(409, "room_inactive", _ROOM_INACTIVE)
        if int(room_row["taken"]) >= int(room_row["bed_count"]):
            raise ApiError(422, "validation_error", _ROOM_FULL)
        new_room_label = str(room_row["label"])

    now_text = clock.format_instant(clock.utc_now())
    left_room_id = current.room_id if "room_id" in changes else None
    new_status = changes.get("status")
    suspending = new_status == "suspended" and current.status != "suspended"
    user_sets: list[str] = []
    user_values: list[object] = []
    resident_sets: list[str] = []
    resident_values: list[object] = []

    if "status" in changes:
        user_sets.append("status = ?")
        user_values.append(changes["status"])
    if suspending:
        user_sets.append("token_version = token_version + 1")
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
        if resident_sets:
            resident_sets.append("updated_at = ?")
            resident_values.append(now_text)
            connection.execute(
                f"UPDATE residents SET {', '.join(resident_sets)} WHERE user_id = ?",
                (*resident_values, resident_id),
            )
        if user_sets:
            user_sets.append("updated_at = ?")
            user_values.append(now_text)
            connection.execute(
                f"UPDATE users SET {', '.join(user_sets)} WHERE id = ?",
                (*user_values, resident_id),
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

    if suspending:
        revoke_live_sessions(connection, resident_id, now_text)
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
    update_fields = dict(changes)
    if new_room_label is not None:
        update_fields["room_label"] = new_room_label
    return current.model_copy(update=update_fields)


@router.post("/residents/{resident_id}/hall-pass/reissue", response_model=HallPass)
def reissue_hall_pass(
    resident_id: str,
    account: OfficeDep,
    connection: ConnectionDep,
) -> HallPass:
    qr_payload = new_hall_pass_token()
    now_text = clock.format_instant(clock.utc_now())
    updated = connection.execute(
        """
        UPDATE residents
        SET qr_token = ?, updated_at = ?
        WHERE user_id = ?
        RETURNING
          (SELECT full_name FROM users WHERE id = residents.user_id) AS full_name,
          (SELECT label FROM rooms WHERE id = residents.room_id) AS room_label
        """,
        (qr_payload, now_text, resident_id),
    ).fetchone()
    if updated is None:
        raise ApiError(404, "not_found", "That record was not found.")
    record_audit(
        connection,
        now_text,
        account.id,
        "hall_pass.reissued",
        "hall_pass",
        resident_id,
        f"{account.full_name} reissued the hall pass for {updated['full_name']}.",
    )
    return HallPass(
        qr_payload=qr_payload,
        full_name=updated["full_name"],
        room_label=updated["room_label"],
    )
