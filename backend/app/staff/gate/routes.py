"""Scan the hall pass, and list recent gate activity."""

from __future__ import annotations

import sqlite3
import uuid
from datetime import date, datetime, timedelta
from typing import Annotated, Literal, NoReturn

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Response
from pydantic import BaseModel, ConfigDict, Field

from app.shared.page import PageDep
from app.residents.outings.transitions import move_outings
from app.residents.permissions.transitions import move_permissions
from app.residents.outings.records import (
    OutingBody,
    expire_passed_plans,
    hours_refusal,
    load_open_outing_rows,
    outing_from_row,
    record_outing,
)
from app.residents.permissions.records import expire_passed_permissions
from app.residents.outings.usable import find_usable_outing
from app.shared import clock
from app.residents.notifications.records import record_late_outings
from app.shared import push
from app.shared.sms import consider_late_notices, send_return_notice_if_due
from app.shared.auth.roles import GATE, require_roles
from app.shared.auth.routes import Account, ConnectionDep
from app.shared.errors import ApiError
from app.shared.presence import move_presence
from app.staff.gate.records import (
    GateActivityPage,
    list_gate_activity,
    normalize_qr_payload,
)

router = APIRouter(prefix="/api/v1/gate", tags=["Gate"])


class ScanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    qr_payload: str = Field(min_length=1, max_length=300)


class ScanExitOuting(BaseModel):
    """Exit nest: outing movement fields plus recorded_at; no booleans."""

    model_config = ConfigDict(extra="forbid")
    id: str
    permission_id: str | None
    outing_type: Literal["ordinary", "late_night", "home_going"]
    status: Literal["planned", "outside", "returned", "cancelled"]
    place: str
    expected_return_at: str
    grace_ends_at: str
    exited_at: str | None
    exit_recorded_by_name: str | None
    returned_at: str | None
    return_recorded_by_name: str | None
    lateness: Literal["on_time", "late"]
    created_at: str
    recorded_at: str


class ScanReturnRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")
    recorded_at: str
    return_timeliness: Literal["on_time", "within_grace", "late"]
    returned_at: str
    return_recorded_by_name: str
    outing_type: Literal["ordinary", "late_night", "home_going"]
    place: str
    expected_return_at: str
    minutes_late: int


class ScanExitResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    outcome: Literal["exit_recorded"] = "exit_recorded"
    full_name: str
    room_label: str
    message: str
    outing: ScanExitOuting


class ScanReturnResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    outcome: Literal["return_recorded"] = "return_recorded"
    full_name: str
    room_label: str
    message: str
    return_record: ScanReturnRecord


ScanResult = ScanExitResult | ScanReturnResult


def _return_timeliness(
    returned_at: str, expected_return_at: str, grace_ends_at: str
) -> Literal["on_time", "within_grace", "late"]:
    if returned_at <= expected_return_at:
        return "on_time"
    if returned_at <= grace_ends_at:
        return "within_grace"
    return "late"


def _minutes_late(returned_at: str, expected_return_at: str, timeliness: str) -> int:
    """Same rule as the late-returns register: late only past grace, counted from expected return."""
    if timeliness != "late":
        return 0
    seconds = (clock.parse_instant(returned_at) - clock.parse_instant(expected_return_at)).total_seconds()
    return int(seconds // 60)


def _exit_outing(outing: OutingBody, recorded_at: str) -> ScanExitOuting:
    kept = outing.model_dump(
        exclude={"starts_at", "qr_visible", "qr_visible_from", "qr_visible_until"}
    )
    return ScanExitOuting(**kept, recorded_at=recorded_at)


gate_account = require_roles(GATE)


GateDep = Annotated[Account, Depends(gate_account)]


def _load_scan_context(
    connection: sqlite3.Connection, qr_payload: str
) -> sqlite3.Row | None:
    token = normalize_qr_payload(qr_payload)
    return connection.execute(
        """
        SELECT
          residents.user_id,
          residents.presence,
          users.full_name,
          users.status,
          rooms.label AS room_label,
          hall_settings.grace_minutes,
          hall_settings.summer_outing_start,
          hall_settings.summer_outing_end,
          hall_settings.winter_outing_start,
          hall_settings.winter_outing_end,
          hall_settings.summer_season_start,
          hall_settings.winter_season_start,
          hall_settings.permission_lead_minutes,
          hall_settings.scan_duplicate_window_seconds,
          open_outing.id AS open_id,
          open_outing.permission_id AS open_permission_id,
          open_outing.type AS open_type,
          open_outing.place AS open_place,
          open_outing.starts_at AS open_starts_at,
          open_outing.expected_return_at AS open_expected_return_at,
          open_outing.grace_ends_at AS open_grace_ends_at,
          open_outing.exited_at AS open_exited_at,
          open_outing.created_at AS open_created_at,
          (
            SELECT MAX(exited_at) FROM outings
            WHERE resident_id = residents.user_id AND exited_at IS NOT NULL
          ) AS last_exited_at,
          (
            SELECT MAX(returned_at) FROM outings
            WHERE resident_id = residents.user_id AND returned_at IS NOT NULL
          ) AS last_returned_at
        FROM residents
        JOIN users ON users.id = residents.user_id
        JOIN rooms ON rooms.id = residents.room_id
        CROSS JOIN hall_settings
        LEFT JOIN outings AS open_outing
          ON open_outing.resident_id = residents.user_id
         AND open_outing.status = 'outside'
        WHERE residents.qr_token = ?
          AND hall_settings.id = 'hall'
        """,
        (token,),
    ).fetchone()


def _last_movement_from_context(ctx: sqlite3.Row) -> str | None:
    exited = ctx["last_exited_at"]
    returned = ctx["last_returned_at"]
    if exited is None:
        return returned
    if returned is None:
        return exited
    return returned if returned >= exited else exited


def _within_duplicate_window(
    last_at: str | None, now_text: str, window_seconds: int
) -> bool:
    if last_at is None or window_seconds <= 0:
        return False
    last = clock.parse_instant(last_at)
    now = clock.parse_instant(now_text)
    return (now - last) <= timedelta(seconds=window_seconds)


def _refuse(code: str, message: str, resident: sqlite3.Row) -> NoReturn:
    raise ApiError(
        409,
        code,
        message,
        details={
            "full_name": resident["full_name"],
            "room_label": resident["room_label"],
            "presence": resident["presence"],
        },
    )


def _record_ordinary_exit(
    connection: sqlite3.Connection,
    *,
    outing_row: sqlite3.Row,
    resident_id: str,
    account: Account,
    now: datetime,
    now_text: str,
    full_name: str,
) -> OutingBody:
    outing_id = outing_row["id"]
    place = outing_row["place"]
    move_outings(
        connection,
        from_statuses=("planned",),
        to_status="outside",
        updated_at=now_text,
        outing_id=outing_id,
        fields={"exited_at": now_text, "exit_recorded_by": account.id},
    )
    move_presence(
        connection,
        user_id=resident_id,
        from_presence="inside",
        to_presence="outside",
        updated_at=now_text,
    )
    record_outing(
        connection,
        now_text,
        account.id,
        "outing.exit",
        outing_id,
        f"{account.full_name} recorded an exit for {full_name} to {place}.",
    )
    return outing_from_row(
        {
            "id": outing_id,
            "permission_id": outing_row["permission_id"],
            "type": outing_row["type"],
            "status": "outside",
            "place": place,
            "starts_at": outing_row["starts_at"],
            "expected_return_at": outing_row["expected_return_at"],
            "grace_ends_at": outing_row["grace_ends_at"],
            "exited_at": now_text,
            "exit_recorded_by_name": account.full_name,
            "returned_at": None,
            "return_recorded_by_name": None,
            "created_at": outing_row["created_at"],
        },
        now=now,
        now_text=now_text,
    )


def _open_permission_exit(
    connection: sqlite3.Connection,
    *,
    permission_id: str,
    permission_type: str,
    short_place: str,
    expected_return_at: str,
    resident_id: str,
    account: Account,
    settings: sqlite3.Row,
    now: datetime,
    now_text: str,
    full_name: str,
) -> OutingBody:
    outing_id = str(uuid.uuid4())
    expected_moment = clock.parse_instant(expected_return_at)
    grace_ends_at = clock.format_instant(
        expected_moment + timedelta(minutes=int(settings["grace_minutes"]))
    )
    day = clock.hall_local_date(expected_moment)
    connection.execute(
        """
        INSERT INTO outings (
          id, resident_id, permission_id, type, status, destination_id, place,
          expected_return_at, grace_ends_at, exited_at, exit_recorded_by,
          returned_at, return_recorded_by, created_at, updated_at, cancelled_at, hall_date
        ) VALUES (
          ?, ?, ?, ?, 'outside', NULL, ?,
          ?, ?, ?, ?,
          NULL, NULL, ?, ?, NULL, ?
        )
        """,
        (
            outing_id,
            resident_id,
            permission_id,
            permission_type,
            short_place,
            expected_return_at,
            grace_ends_at,
            now_text,
            account.id,
            now_text,
            now_text,
            day,
        ),
    )
    move_permissions(
        connection,
        from_statuses=("approved",),
        to_status="in_use",
        updated_at=now_text,
        permission_id=permission_id,
    )
    move_presence(
        connection,
        user_id=resident_id,
        from_presence="inside",
        to_presence="outside",
        updated_at=now_text,
    )
    record_outing(
        connection,
        now_text,
        account.id,
        "outing.exit",
        outing_id,
        f"{account.full_name} recorded an exit for {full_name} to {short_place}.",
    )
    return outing_from_row(
        {
            "id": outing_id,
            "permission_id": permission_id,
            "type": permission_type,
            "status": "outside",
            "place": short_place,
            "starts_at": None,
            "expected_return_at": expected_return_at,
            "grace_ends_at": grace_ends_at,
            "exited_at": now_text,
            "exit_recorded_by_name": account.full_name,
            "returned_at": None,
            "return_recorded_by_name": None,
            "created_at": now_text,
        },
        now=now,
        now_text=now_text,
    )


def _record_return(
    connection: sqlite3.Connection,
    *,
    outing_id: str,
    resident_id: str,
    permission_id: str | None,
    account: Account,
    now_text: str,
    full_name: str,
    place: str,
) -> None:
    # She is still outside here. A late notice is due before the return
    # changes that, including when nobody has opened the register.
    consider_late_notices(connection, now_text)
    move_outings(
        connection,
        from_statuses=("outside",),
        to_status="returned",
        updated_at=now_text,
        outing_id=outing_id,
        fields={"returned_at": now_text, "return_recorded_by": account.id},
    )
    move_presence(
        connection,
        user_id=resident_id,
        from_presence="outside",
        to_presence="inside",
        updated_at=now_text,
    )
    if permission_id is not None:
        move_permissions(
            connection,
            from_statuses=("in_use",),
            to_status="completed",
            updated_at=now_text,
            permission_id=permission_id,
        )
    record_outing(
        connection,
        now_text,
        account.id,
        "outing.return",
        outing_id,
        f"{account.full_name} recorded a return for {full_name} from {place}.",
    )
    send_return_notice_if_due(connection, outing_id=outing_id, now_text=now_text)


@router.post("/scans", response_model=ScanResult)
def scan_hall_pass(
    body: ScanRequest,
    account: GateDep,
    connection: ConnectionDep,
    background_tasks: BackgroundTasks,
) -> ScanResult:
    resident = _load_scan_context(connection, body.qr_payload)
    if resident is None:
        raise ApiError(404, "unknown_hall_pass", "That hall pass was not recognised.")
    full_name = resident["full_name"]
    room_label = resident["room_label"]
    presence = resident["presence"]
    resident_id = resident["user_id"]
    # Suspension blocks a new exit. A resident already outside may still return.
    if resident["status"] != "active" and presence != "outside":
        _refuse(
            "resident_suspended",
            "This resident account is suspended. Contact the Hall Office.",
            resident,
        )

    now = clock.utc_now()
    now_text = clock.format_instant(now)
    plans_expired = expire_passed_plans(connection, resident_id, now_text)
    perms_expired = expire_passed_permissions(connection, now_text, resident_id=resident_id)
    if plans_expired or perms_expired:
        connection.commit()

    last_at = _last_movement_from_context(resident)
    if _within_duplicate_window(
        last_at, now_text, int(resident["scan_duplicate_window_seconds"])
    ):
        if presence == "outside":
            exit_clock = clock.hall_time_12(last_at or now_text)
            message = (
                f"This resident is already recorded as outside (exit {exit_clock}). "
                "Ask the resident to present the same hall pass on return. "
                "The register already has an exit."
            )
        else:
            message = (
                "This resident was just recorded at the gate. "
                "Wait a moment before scanning again."
            )
        _refuse("duplicate_scan", message, resident)

    has_stray_outside = resident["open_id"] is not None
    if presence == "inside" and has_stray_outside:
        _refuse("open_outing_exists", "This resident already has an open outing outside.", resident)

    if presence == "outside":
        if not has_stray_outside:
            _refuse(
                "no_outing_planned",
                "This resident is marked outside but no open outing was found to return on.",
                resident,
            )
        # Her late row and late push are due before the return, as the SMS is.
        background_tasks.add_task(push.dispatch, record_late_outings(connection, now_text))
        _record_return(
            connection,
            outing_id=resident["open_id"],
            resident_id=resident_id,
            permission_id=resident["open_permission_id"],
            account=account,
            now_text=now_text,
            full_name=full_name,
            place=resident["open_place"],
        )
        timeliness = _return_timeliness(
            now_text, resident["open_expected_return_at"], resident["open_grace_ends_at"]
        )
        message = (
            "Late. Status is now inside."
            if timeliness == "late"
            else "On time. Status is now inside."
        )
        return ScanReturnResult(
            full_name=full_name,
            room_label=room_label,
            message=message,
            return_record=ScanReturnRecord(
                recorded_at=now_text,
                return_timeliness=timeliness,
                returned_at=now_text,
                return_recorded_by_name=account.full_name,
                outing_type=resident["open_type"],
                place=resident["open_place"],
                expected_return_at=resident["open_expected_return_at"],
                minutes_late=_minutes_late(
                    now_text, resident["open_expected_return_at"], timeliness
                ),
            ),
        )

    open_rows = load_open_outing_rows(connection, resident_id)
    usable = find_usable_outing(
        connection,
        resident_id,
        now,
        int(resident["permission_lead_minutes"]),
        outing_rows=open_rows,
    )
    if usable is None:
        _refuse(
            "no_outing_planned",
            "There is no planned outing for this resident to leave on.",
            resident,
        )
    if not usable.is_open:
        if usable.kind == "permission":
            _refuse(
                "permission_not_yet_valid",
                "That permission is not yet valid for leaving.",
                resident,
            )
        _refuse(
            "outing_not_yet_open",
            "This outing opens 30 minutes before its start. Ask her to come back then.",
            resident,
        )
    if usable.kind == "ordinary":
        if hours_refusal(now, resident) is not None:
            _refuse(
                "outside_ordinary_hours",
                "Ordinary outings can only leave during ordinary hours.",
                resident,
            )
        assert usable.outing_id is not None
        matched_row = next(r for r in open_rows if r["id"] == usable.outing_id)
        outing = _record_ordinary_exit(
            connection,
            outing_row=matched_row,
            resident_id=resident_id,
            account=account,
            now=now,
            now_text=now_text,
            full_name=full_name,
        )
    else:
        assert usable.permission_id is not None
        if any(r["expected_return_at"] == usable.expected_return_at for r in open_rows):
            _refuse(
                "return_already_planned",
                "This resident already has an outing ending at that time.",
                resident,
            )
        outing = _open_permission_exit(
            connection,
            permission_id=usable.permission_id,
            permission_type=usable.outing_type,
            short_place=usable.place,
            expected_return_at=usable.expected_return_at,
            resident_id=resident_id,
            account=account,
            settings=resident,
            now=now,
            now_text=now_text,
            full_name=full_name,
        )
    return ScanExitResult(
        full_name=full_name,
        room_label=room_label,
        message="The resident is now outside.",
        outing=_exit_outing(outing, now_text),
    )


@router.get("/activity", response_model=GateActivityPage)
def gate_activity(
    _account: GateDep,
    connection: ConnectionDep,
    page: PageDep,
    q: Annotated[str | None, Query(max_length=80)] = None,
    event: Annotated[
        Literal["exit", "return", "guest_arrival", "guest_departure"] | None, Query()
    ] = None,
    from_day: Annotated[date | None, Query(alias="from")] = None,
    to_day: Annotated[date | None, Query(alias="to")] = None,
) -> GateActivityPage:
    from app.shared.inbox import hall_day_bounds

    start, end = hall_day_bounds(from_day, to_day)
    return list_gate_activity(
        connection,
        limit=page.limit,
        offset=page.offset,
        q=q,
        event=event,
        from_at=start,
        to_at=end,
    )


@router.get("/activity/export")
def export_gate_activity(
    _account: GateDep,
    connection: ConnectionDep,
    q: Annotated[str | None, Query(max_length=80)] = None,
    event: Annotated[
        Literal["exit", "return", "guest_arrival", "guest_departure"] | None, Query()
    ] = None,
    from_day: Annotated[date | None, Query(alias="from")] = None,
    to_day: Annotated[date | None, Query(alias="to")] = None,
) -> Response:
    from app.shared.inbox import hall_day_bounds
    from app.staff.gate.records import build_gate_activity_csv

    start, end = hall_day_bounds(from_day, to_day)
    body = build_gate_activity_csv(
        connection,
        q=q,
        event=event,
        from_at=start,
        to_at=end,
    )
    return Response(
        content=body,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="gate-activity.csv"'},
    )
