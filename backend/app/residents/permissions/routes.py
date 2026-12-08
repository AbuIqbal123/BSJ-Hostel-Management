"""Late-night and home-going requests on the resident phone."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, Query
from pydantic import BaseModel, ConfigDict, Field

from app.shared.page import PageDep
from app.residents.home.routes import ResidentDep
from app.residents.permissions.transitions import move_permissions
from app.residents.permissions.records import (
    DEPARTURE_PAST_SKEW,
    PermissionBody,
    PermissionPageBody,
    PermissionStatus,
    expire_passed_permissions,
    list_own,
    load_permission,
    permission_from_row,
    record_permission,
)
from app.residents.notifications.records import request_push
from app.shared import clock, push
from app.shared.auth.routes import ConnectionDep
from app.shared.errors import ApiError

router = APIRouter(prefix="/api/v1", tags=["Resident"])

# Phones and the hall clock can disagree by a little; allow a short skew.
LATE_NIGHT_SAME_DAY = (
    "A late-night return has to be the same day. Only 12:00 AM can be the next day."
)


class LateNightCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    permission_type: Literal["late_night"]
    short_place: str = Field(min_length=1, max_length=120)
    destination_detail: str | None = Field(default=None, min_length=1, max_length=120)
    reason: str = Field(min_length=1, max_length=500)
    departure_at: str
    expected_return_at: str


class HomeGoingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    permission_type: Literal["home_going"]
    short_place: str = Field(min_length=1, max_length=120)
    address: str = Field(min_length=1, max_length=300)
    reason: str = Field(min_length=1, max_length=500)
    departure_at: str
    expected_return_at: str


PermissionCreate = Annotated[
    LateNightCreate | HomeGoingCreate,
    Field(discriminator="permission_type"),
]


def _required_text(value: str, *, field: str, label: str) -> str:
    text = value.strip()
    if not text:
        raise ApiError(422, "validation_error", f"{label} is required.", field=field)
    return text


def _optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    text = value.strip()
    return text or None


def _require_same_late_night(
    departure: datetime,
    expected_return: datetime,
) -> None:
    leave = departure.astimezone(clock.HALL_ZONE)
    back = expected_return.astimezone(clock.HALL_ZONE)
    if leave.date() == back.date():
        return
    next_day = leave.date() + timedelta(days=1)
    if back.date() == next_day and (back.hour, back.minute) == (0, 0):
        return
    raise ApiError(
        422,
        "validation_error",
        LATE_NIGHT_SAME_DAY,
        field="expected_return_at",
    )


class _PermissionFields(BaseModel):
    model_config = ConfigDict(extra="forbid")
    permission_type: Literal["late_night", "home_going"]
    short_place: str
    destination_detail: str | None
    address: str | None
    reason: str
    departure_at: str
    expected_return_at: str
    label: str


def _permission_fields(
    body: LateNightCreate | HomeGoingCreate,
    now: datetime,
) -> _PermissionFields:
    departure = clock.wire_instant(body.departure_at, field="departure_at")
    expected_return = clock.wire_instant(body.expected_return_at, field="expected_return_at")
    if departure < now - DEPARTURE_PAST_SKEW:
        raise ApiError(
            422,
            "validation_error",
            "The departure must not be in the past.",
            field="departure_at",
        )
    if expected_return <= departure:
        raise ApiError(
            422,
            "validation_error",
            "The expected return must be after the departure.",
        )
    if body.permission_type == "late_night":
        _require_same_late_night(departure, expected_return)
        destination_detail = _optional_text(body.destination_detail)
        address = None
        label = "late-night"
    else:
        destination_detail = None
        address = _required_text(body.address, field="address", label="Address")
        label = "home-going"
    return _PermissionFields(
        permission_type=body.permission_type,
        short_place=_required_text(body.short_place, field="short_place", label="Short place"),
        destination_detail=destination_detail,
        address=address,
        reason=_required_text(body.reason, field="reason", label="Reason"),
        departure_at=body.departure_at,
        expected_return_at=body.expected_return_at,
        label=label,
    )


@router.get("/me/permissions", response_model=PermissionPageBody)
def list_own_permissions(
    account: ResidentDep,
    connection: ConnectionDep,
    page: PageDep,
    status: Annotated[PermissionStatus | None, Query()] = None,
) -> PermissionPageBody:
    limit = page.limit
    offset = page.offset
    return list_own(
        connection,
        resident_id=account.id,
        status=status,
        limit=limit,
        offset=offset,
    )


@router.post("/me/permissions", status_code=201, response_model=PermissionBody)
def submit_permission(
    body: PermissionCreate,
    account: ResidentDep,
    connection: ConnectionDep,
    background_tasks: BackgroundTasks,
) -> PermissionBody:
    now = clock.utc_now()
    fields = _permission_fields(body, now)
    now_text = clock.format_instant(now)
    expire_passed_permissions(connection, now_text, resident_id=account.id)
    permission_id = str(uuid.uuid4())
    connection.execute(
        """
        INSERT INTO permissions (
          id, resident_id, type, status, short_place, destination_detail, address,
          reason, departure_at, expected_return_at, decided_by, decided_at,
          decision_note, created_at, updated_at
        ) VALUES (
          ?, ?, ?, 'pending', ?, ?, ?,
          ?, ?, ?, NULL, NULL,
          NULL, ?, ?
        )
        """,
        (
            permission_id,
            account.id,
            fields.permission_type,
            fields.short_place,
            fields.destination_detail,
            fields.address,
            fields.reason,
            fields.departure_at,
            fields.expected_return_at,
            now_text,
            now_text,
        ),
    )
    record_permission(
        connection,
        now_text,
        account.id,
        "permission.submitted",
        permission_id,
        f"{account.full_name} submitted a {fields.label} permission for {fields.short_place}.",
    )
    background_tasks.add_task(
        push.dispatch,
        [
            request_push(
                kind="permission_requested",
                record_id=permission_id,
                resident_id=account.id,
                resident_name=account.full_name,
                room_label=account.room_label,
                what=f"a {fields.label} permission for {fields.short_place}",
            )
        ],
    )
    return PermissionBody(
        id=permission_id,
        permission_type=fields.permission_type,
        status="pending",
        short_place=fields.short_place,
        destination_detail=fields.destination_detail,
        address=fields.address,
        reason=fields.reason,
        departure_at=fields.departure_at,
        expected_return_at=fields.expected_return_at,
        decision_note=None,
        decided_at=None,
        decided_by=None,
        created_at=now_text,
    )


@router.patch("/me/permissions/{permission_id}", response_model=PermissionBody)
def update_permission(
    permission_id: str,
    body: PermissionCreate,
    account: ResidentDep,
    connection: ConnectionDep,
) -> PermissionBody:
    row = connection.execute(
        "SELECT resident_id, status, type, created_at FROM permissions WHERE id = ?",
        (permission_id,),
    ).fetchone()
    if row is None or row["resident_id"] != account.id:
        raise ApiError(404, "not_found", "That record was not found.")
    if row["status"] != "pending":
        raise ApiError(
            409,
            "not_editable",
            "Only a pending permission can be changed.",
        )
    if body.permission_type != row["type"]:
        raise ApiError(
            422,
            "validation_error",
            "The kind of permission cannot be changed.",
            field="permission_type",
        )
    now = clock.utc_now()
    fields = _permission_fields(body, now)
    now_text = clock.format_instant(now)
    updated = connection.execute(
        """
        UPDATE permissions
        SET short_place = ?, destination_detail = ?, address = ?, reason = ?,
            departure_at = ?, expected_return_at = ?, updated_at = ?
        WHERE id = ? AND resident_id = ? AND status = 'pending'
        RETURNING id
        """,
        (
            fields.short_place,
            fields.destination_detail,
            fields.address,
            fields.reason,
            fields.departure_at,
            fields.expected_return_at,
            now_text,
            permission_id,
            account.id,
        ),
    ).fetchone()
    if updated is None:
        raise ApiError(409, "not_editable", "Only a pending permission can be changed.")
    record_permission(
        connection,
        now_text,
        account.id,
        "permission.updated",
        permission_id,
        f"{account.full_name} changed a {fields.label} permission for {fields.short_place}.",
    )
    return PermissionBody(
        id=permission_id,
        permission_type=fields.permission_type,
        status="pending",
        short_place=fields.short_place,
        destination_detail=fields.destination_detail,
        address=fields.address,
        reason=fields.reason,
        departure_at=fields.departure_at,
        expected_return_at=fields.expected_return_at,
        decision_note=None,
        decided_at=None,
        decided_by=None,
        created_at=row["created_at"],
    )


@router.get("/me/permissions/{permission_id}", response_model=PermissionBody)
def get_own_permission(
    permission_id: str,
    account: ResidentDep,
    connection: ConnectionDep,
) -> PermissionBody:
    row = connection.execute(
        """
        SELECT
          permissions.id,
          permissions.type,
          permissions.status,
          permissions.short_place,
          permissions.destination_detail,
          permissions.address,
          permissions.reason,
          permissions.departure_at,
          permissions.expected_return_at,
          permissions.decision_note,
          permissions.decided_at,
          permissions.created_at,
          decider.full_name AS decided_by
        FROM permissions
        LEFT JOIN users AS decider ON decider.id = permissions.decided_by
        WHERE permissions.id = ? AND permissions.resident_id = ?
        """,
        (permission_id, account.id),
    ).fetchone()
    if row is None:
        raise ApiError(404, "not_found", "That record was not found.")
    return permission_from_row(row)


@router.post("/me/permissions/{permission_id}/cancel", response_model=PermissionBody)
def cancel_permission(
    permission_id: str,
    account: ResidentDep,
    connection: ConnectionDep,
) -> PermissionBody:
    now_text = clock.format_instant(clock.utc_now())
    expired = expire_passed_permissions(
        connection,
        now_text,
        resident_id=account.id,
        permission_id=permission_id,
    )
    moved = move_permissions(
        connection,
        from_statuses=("pending", "approved"),
        to_status="cancelled",
        updated_at=now_text,
        permission_id=permission_id,
        resident_id=account.id,
    )
    updated = moved[0] if moved else None
    if updated is None:
        current = connection.execute(
            "SELECT resident_id, status FROM permissions WHERE id = ?",
            (permission_id,),
        ).fetchone()
        if current is None or current["resident_id"] != account.id:
            raise ApiError(404, "not_found", "That record was not found.")
        if expired > 0:
            connection.commit()
        if current["status"] == "in_use":
            raise ApiError(
                409,
                "permission_in_use",
                "The gate has already recorded an exit on this permission, so it cannot be cancelled.",
            )
        raise ApiError(
            409,
            "not_cancellable",
            "Only a pending or approved permission can be cancelled "
            f"(current status: {current['status']}).",
        )
    label = "late-night" if updated["type"] == "late_night" else "home-going"
    record_permission(
        connection,
        now_text,
        account.id,
        "permission.cancelled",
        permission_id,
        f"{account.full_name} cancelled a {label} permission for {updated['short_place']}.",
    )
    return load_permission(connection, permission_id)
