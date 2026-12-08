"""Ordinary outings. The destination list, plans for each return, and changing or cancelling one plan."""

from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timedelta


from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from app.shared.page import PageDep
from app.shared import clock
from app.shared.schemas import Destination, DestinationList
from app.shared.auth.routes import AccountDep, ConnectionDep
from app.shared.errors import ApiError
from app.residents.home.routes import ResidentDep
from app.residents.outings.transitions import move_outings
from app.residents.outings.records import (
    OutingBody,
    can_modify_outing,
    expire_passed_plans,
    hours_refusal,
    load_current_outing,
    list_upcoming_page,
    ordinary_window_is_open,
    outing_from_row,
    qr_window,
    record_outing,
)
from app.residents.permissions.records import expire_passed_permissions

router = APIRouter(prefix="/api/v1", tags=["Resident"])


def _active_destinations(connection: sqlite3.Connection) -> list[Destination]:
    rows = connection.execute(
        """
        SELECT id, name, is_other
        FROM destinations
        WHERE is_active = 1
        ORDER BY is_other, name COLLATE NOCASE, id
        """
    ).fetchall()
    return [
        Destination(
            id=row["id"],
            name=row["name"],
            source="custom" if row["is_other"] else "preset",
            status="active",
        )
        for row in rows
    ]


@router.get("/destinations", response_model=DestinationList)
def list_destinations(_account: AccountDep, connection: ConnectionDep) -> DestinationList:
    return DestinationList(items=_active_destinations(connection))


class PlanOutingRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    destination_id: str
    destination_text: str | None = Field(default=None, min_length=1, max_length=120)
    starts_at: str
    expected_return_at: str


_WINDOW_MESSAGE = {
    "outside_ordinary_hours": "That return is outside ordinary hours.",
    "permission_required": "That return is outside ordinary hours. Please submit a permission request.",
}


def _remembered_place_from_row(
    row: sqlite3.Row, body: PlanOutingRequest
) -> tuple[str | None, str]:
    if row["destination_id"] is None:
        raise ApiError(422, "validation_error", "Choose a destination from the list.")
    if row["destination_is_other"]:
        place = (body.destination_text or "").strip()
        if not place:
            raise ApiError(422, "validation_error", "Destination text is required.")
        return None, place
    return row["destination_id"], row["destination_name"]


def _settings_and_destination(
    connection: sqlite3.Connection, destination_id: str
) -> sqlite3.Row:
    return connection.execute(
        """
        SELECT
          h.grace_minutes,
          h.summer_outing_start,
          h.summer_outing_end,
          h.winter_outing_start,
          h.winter_outing_end,
          h.summer_season_start,
          h.winter_season_start,
          d.id AS destination_id,
          d.name AS destination_name,
          d.is_other AS destination_is_other
        FROM hall_settings AS h
        LEFT JOIN destinations AS d ON d.id = ? AND d.is_active = 1
        WHERE h.id = 'hall'
        """,
        (destination_id,),
    ).fetchone()


def _open_window_rows(connection: sqlite3.Connection, resident_id: str) -> list[sqlite3.Row]:
    return connection.execute(
        """
        SELECT id, type, status, starts_at, expected_return_at, exited_at, hall_date
        FROM outings
        WHERE resident_id = ? AND status IN ('planned', 'outside')
        """,
        (resident_id,),
    ).fetchall()


def _own_outing(connection: sqlite3.Connection, outing_id: str, resident_id: str) -> sqlite3.Row:
    row = connection.execute(
        """
        SELECT id, resident_id, permission_id, type, status, place,
               starts_at, expected_return_at, grace_ends_at, exited_at, created_at
        FROM outings
        WHERE id = ?
        """,
        (outing_id,),
    ).fetchone()
    if row is None or row["resident_id"] != resident_id:
        raise ApiError(404, "not_found", "That record was not found.")
    return row


def _own_outing_with_context(
    connection: sqlite3.Connection,
    outing_id: str,
    resident_id: str,
    destination_id: str,
) -> sqlite3.Row:
    row = connection.execute(
        """
        SELECT
          o.id, o.resident_id, o.permission_id, o.type, o.status, o.place,
          o.starts_at, o.expected_return_at, o.exited_at, o.created_at,
          h.grace_minutes,
          h.summer_outing_start,
          h.summer_outing_end,
          h.winter_outing_start,
          h.winter_outing_end,
          h.summer_season_start,
          h.winter_season_start,
          d.id AS destination_id,
          d.name AS destination_name,
          d.is_other AS destination_is_other
        FROM outings AS o
        CROSS JOIN hall_settings AS h
        LEFT JOIN destinations AS d ON d.id = ? AND d.is_active = 1
        WHERE o.id = ? AND h.id = 'hall'
        """,
        (destination_id, outing_id),
    ).fetchone()
    if row is None or row["resident_id"] != resident_id:
        raise ApiError(404, "not_found", "That record was not found.")
    return row


def _require_ordinary_times(
    body: PlanOutingRequest, settings: sqlite3.Row, now_text: str
) -> tuple[datetime, datetime]:
    moment = clock.wire_instant(body.expected_return_at)
    start = clock.wire_instant(body.starts_at)
    if body.expected_return_at <= now_text:
        raise ApiError(422, "validation_error", "The expected return must be in the future.")
    refusal = hours_refusal(moment, settings)
    if refusal is not None:
        raise ApiError(409, refusal, _WINDOW_MESSAGE[refusal])
    if body.starts_at <= now_text:
        raise ApiError(422, "validation_error", "The outing start must be in the future.")
    if body.starts_at >= body.expected_return_at:
        raise ApiError(422, "validation_error", "The expected return must be after the start.")
    if clock.hall_local_date(start) != clock.hall_local_date(moment):
        raise ApiError(
            422,
            "validation_error",
            "An ordinary outing starts and returns on the same hall day.",
        )
    start_refusal = hours_refusal(start, settings)
    if start_refusal == "outside_ordinary_hours":
        raise ApiError(409, start_refusal, "That start is outside ordinary hours.")
    if start_refusal == "permission_required":
        raise ApiError(
            409,
            start_refusal,
            "That start is outside ordinary hours. Please submit a permission request.",
        )
    return start, moment


def _refuse_unless_changeable(row: sqlite3.Row, now: datetime) -> None:
    if row["status"] == "outside":
        raise ApiError(409, "already_outside", "You are already outside.")
    if row["status"] != "planned" or row["type"] != "ordinary":
        raise ApiError(409, "no_outing_planned", "There is no planned outing.")
    if not can_modify_outing(
        outing_type=row["type"],
        status=row["status"],
        starts_at=row["starts_at"],
        expected_return_at=row["expected_return_at"],
        exited_at=row["exited_at"],
        now=now,
    ):
        raise ApiError(
            409,
            "outing_window_open",
            "You cannot change this outing while its window is open.",
        )


@router.post("/me/outings", status_code=201, response_model=OutingBody)
def plan_outing(
    body: PlanOutingRequest,
    account: ResidentDep,
    connection: ConnectionDep,
) -> OutingBody:
    now = clock.utc_now()
    now_text = clock.format_instant(now)
    settings = _settings_and_destination(connection, body.destination_id)
    _start, moment = _require_ordinary_times(body, settings, now_text)
    destination_id, place = _remembered_place_from_row(settings, body)
    plans_expired = expire_passed_plans(connection, account.id, now_text)
    perms_expired = expire_passed_permissions(connection, now_text, resident_id=account.id)
    day = clock.hall_local_date(moment)
    opening, _, _ = qr_window(
        outing_type="ordinary",
        status="planned",
        starts_at=body.starts_at,
        expected_return_at=body.expected_return_at,
        exited_at=None,
        now=now,
    )
    open_rows = _open_window_rows(connection, account.id)
    if opening and ordinary_window_is_open(connection, account.id, now, rows=open_rows):
        if plans_expired or perms_expired:
            connection.commit()
        raise ApiError(
            409,
            "outing_window_open",
            "You cannot start another outing while one is inside its window.",
        )
    if any(r["expected_return_at"] == body.expected_return_at for r in open_rows):
        if plans_expired or perms_expired:
            connection.commit()
        raise ApiError(409, "return_already_planned", "You already have an outing ending at that time.")
    outing_id = str(uuid.uuid4())
    grace_ends_at = clock.format_instant(moment + timedelta(minutes=int(settings["grace_minutes"])))
    connection.execute(
        """
        INSERT INTO outings (
          id, resident_id, permission_id, type, status, destination_id, place,
          starts_at, expected_return_at, grace_ends_at, exited_at, exit_recorded_by,
          returned_at, return_recorded_by, created_at, updated_at, cancelled_at,
          hall_date
        ) VALUES (
          ?, ?, NULL, 'ordinary', 'planned', ?, ?,
          ?, ?, ?, NULL, NULL,
          NULL, NULL, ?, ?, NULL, ?
        )
        """,
        (
            outing_id,
            account.id,
            destination_id,
            place,
            body.starts_at,
            body.expected_return_at,
            grace_ends_at,
            now_text,
            now_text,
            day,
        ),
    )
    record_outing(
        connection,
        now_text,
        account.id,
        "outing.planned",
        outing_id,
        f"{account.full_name} planned an outing to {place}.",
    )
    return outing_from_row(
        {
            "id": outing_id,
            "permission_id": None,
            "type": "ordinary",
            "status": "planned",
            "place": place,
            "starts_at": body.starts_at,
            "expected_return_at": body.expected_return_at,
            "grace_ends_at": grace_ends_at,
            "exited_at": None,
            "exit_recorded_by_name": None,
            "returned_at": None,
            "return_recorded_by_name": None,
            "created_at": now_text,
        },
        now=now,
        now_text=now_text,
    )


@router.patch("/me/outings/{outing_id}", response_model=OutingBody)
def update_outing(
    outing_id: str,
    body: PlanOutingRequest,
    account: ResidentDep,
    connection: ConnectionDep,
) -> OutingBody:
    now = clock.utc_now()
    now_text = clock.format_instant(now)
    plans_expired = expire_passed_plans(connection, account.id, now_text)
    perms_expired = expire_passed_permissions(connection, now_text, resident_id=account.id)
    if plans_expired or perms_expired:
        connection.commit()
    outing = _own_outing_with_context(connection, outing_id, account.id, body.destination_id)
    _refuse_unless_changeable(outing, now)
    _start, moment = _require_ordinary_times(body, outing, now_text)
    destination_id, place = _remembered_place_from_row(outing, body)
    open_rows = _open_window_rows(connection, account.id)
    if any(
        r["id"] != outing_id and r["expected_return_at"] == body.expected_return_at
        for r in open_rows
    ):
        raise ApiError(409, "return_already_planned", "You already have an outing ending at that time.")
    opening, _, _ = qr_window(
        outing_type="ordinary",
        status="planned",
        starts_at=body.starts_at,
        expected_return_at=body.expected_return_at,
        exited_at=None,
        now=now,
    )
    if opening and ordinary_window_is_open(
        connection, account.id, now, except_outing_id=outing_id, rows=open_rows
    ):
        raise ApiError(
            409,
            "outing_window_open",
            "You cannot start another outing while one is inside its window.",
        )
    grace_ends_at = clock.format_instant(moment + timedelta(minutes=int(outing["grace_minutes"])))
    day = clock.hall_local_date(moment)
    changed = connection.execute(
        """
        UPDATE outings
        SET destination_id = ?, place = ?, starts_at = ?, expected_return_at = ?,
            grace_ends_at = ?, hall_date = ?, updated_at = ?
        WHERE id = ? AND resident_id = ? AND type = 'ordinary' AND status = 'planned'
        """,
        (
            destination_id,
            place,
            body.starts_at,
            body.expected_return_at,
            grace_ends_at,
            day,
            now_text,
            outing_id,
            account.id,
        ),
    )
    if changed.rowcount != 1:
        raise ApiError(409, "no_outing_planned", "There is no planned outing.")
    record_outing(
        connection,
        now_text,
        account.id,
        "outing.updated",
        outing_id,
        f"{account.full_name} changed a planned outing to {place}.",
    )
    return outing_from_row(
        {
            "id": outing_id,
            "permission_id": outing["permission_id"],
            "type": "ordinary",
            "status": "planned",
            "place": place,
            "starts_at": body.starts_at,
            "expected_return_at": body.expected_return_at,
            "grace_ends_at": grace_ends_at,
            "exited_at": None,
            "exit_recorded_by_name": None,
            "returned_at": None,
            "return_recorded_by_name": None,
            "created_at": outing["created_at"],
        },
        now=now,
        now_text=now_text,
    )


class CurrentOuting(BaseModel):
    model_config = ConfigDict(extra="forbid")
    outing: OutingBody | None


class OutingList(BaseModel):
    model_config = ConfigDict(extra="forbid")
    total: int
    limit: int
    offset: int
    items: list[OutingBody]


@router.get("/me/outings", response_model=OutingList)
def list_outings(
    account: ResidentDep,
    connection: ConnectionDep,
    page: PageDep,
) -> OutingList:
    limit = page.limit
    offset = page.offset
    total, items = list_upcoming_page(
        connection, account.id, limit=limit, offset=offset
    )
    return OutingList(
        total=total,
        limit=limit,
        offset=offset,
        items=items,
    )


@router.get("/me/outings/current", response_model=CurrentOuting)
def current_outing(account: ResidentDep, connection: ConnectionDep) -> CurrentOuting:
    now = clock.utc_now()
    return CurrentOuting(outing=load_current_outing(connection, account.id, now))


@router.post("/me/outings/{outing_id}/cancel", response_model=OutingBody)
def cancel_outing(outing_id: str, account: ResidentDep, connection: ConnectionDep) -> OutingBody:
    now = clock.utc_now()
    now_text = clock.format_instant(now)
    plans_expired = expire_passed_plans(connection, account.id, now_text)
    perms_expired = expire_passed_permissions(connection, now_text, resident_id=account.id)
    # A passed plan is already cancelled. Keep that if this request is refused.
    if plans_expired or perms_expired:
        connection.commit()
    outing = _own_outing(connection, outing_id, account.id)
    _refuse_unless_changeable(outing, now)
    moved = move_outings(
        connection,
        from_statuses=("planned",),
        to_status="cancelled",
        updated_at=now_text,
        outing_id=outing["id"],
        fields={"cancelled_at": now_text},
    )
    if not moved:
        raise ApiError(409, "no_outing_planned", "There is no planned outing.")
    record_outing(
        connection,
        now_text,
        account.id,
        "outing.cancelled",
        outing["id"],
        f"{account.full_name} cancelled a planned outing to {outing['place']}.",
    )
    return outing_from_row(
        {
            "id": outing["id"],
            "permission_id": outing["permission_id"],
            "type": outing["type"],
            "status": "cancelled",
            "place": outing["place"],
            "starts_at": outing["starts_at"],
            "expected_return_at": outing["expected_return_at"],
            "grace_ends_at": outing["grace_ends_at"],
            "exited_at": outing["exited_at"],
            "exit_recorded_by_name": None,
            "returned_at": None,
            "return_recorded_by_name": None,
            "created_at": outing["created_at"],
        },
        now=now,
        now_text=now_text,
    )
