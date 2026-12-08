"""What the resident sees when she opens the phone."""

from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict

from app.shared.page import PageDep
from app.shared import clock
from app.shared.auth.roles import RESIDENT, require_roles
from app.shared.auth.routes import Account, ConnectionDep
from app.shared.inbox import decode_cursor, encode_cursor
from app.residents.outings.records import OutingBody, UpcomingOuting, expire_passed_plans, load_current_outing, load_open_outing_rows, load_upcoming_outings, ordinary_window_is_open
from app.residents.permissions.records import PermissionBody, expire_passed_permissions, permission_from_row
from app.residents.home.records import (
    HistoryEvent,
    HistoryItem,
    HistoryKind,
    hall_pass_outing_type,
    history_items,
    load_live_permission_rows,
    recent_history,
)

router = APIRouter(prefix="/api/v1", tags=["Resident"])


class HistoryList(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[HistoryItem]
    next_cursor: str | None = None


class HomeResident(BaseModel):
    model_config = ConfigDict(extra="forbid")
    full_name: str
    enrolment_number: str
    course: str | None
    room_label: str
    block_name: str
    presence: Literal["inside", "outside"]
    hall_name: str
    permissions_requested: int
    permissions_rejected: int
    ordinary_returns: int
    late_night_returns: int
    home_going_returns: int
    guest_stays: int


class OrdinaryHours(BaseModel):
    model_config = ConfigDict(extra="forbid")
    summer_outing_start: str
    summer_outing_end: str
    winter_outing_start: str
    winter_outing_end: str
    summer_season_start: str
    winter_season_start: str


class ResidentHome(BaseModel):
    model_config = ConfigDict(extra="forbid")
    resident: HomeResident
    ordinary_outing_active: bool
    ordinary_hours: OrdinaryHours
    hall_pass_outing_type: Literal["ordinary", "late_night", "home_going"] | None
    current_outing: OutingBody | None
    upcoming_outings: list[UpcomingOuting]
    active_permission: PermissionBody | None
    recent_history: list[HistoryEvent]
    notifications_unread: bool
    notifications_unread_count: int


resident_account = require_roles(RESIDENT)


ResidentDep = Annotated[Account, Depends(resident_account)]


@router.get("/me/home", response_model=ResidentHome)
def resident_home(account: ResidentDep, connection: ConnectionDep) -> ResidentHome:
    now = clock.utc_now()
    summary = connection.execute(
        """
        SELECT
          hall_settings.hall_name,
          hall_settings.permission_lead_minutes,
          hall_settings.summer_outing_start,
          hall_settings.summer_outing_end,
          hall_settings.winter_outing_start,
          hall_settings.winter_outing_end,
          hall_settings.summer_season_start,
          hall_settings.winter_season_start,
          perm_counts.permissions_requested,
          perm_counts.permissions_rejected,
          outing_counts.ordinary_returns,
          outing_counts.late_night_returns,
          outing_counts.home_going_returns,
          guest_counts.guest_stays,
          unread_counts.unread
        FROM hall_settings
        CROSS JOIN (
          SELECT
            COUNT(*) AS permissions_requested,
            COALESCE(SUM(CASE WHEN status = 'rejected' THEN 1 ELSE 0 END), 0)
              AS permissions_rejected
          FROM permissions
          WHERE resident_id = ?
        ) AS perm_counts
        CROSS JOIN (
          SELECT
            COUNT(*) AS _total_returned,
            COALESCE(SUM(CASE WHEN type = 'ordinary' THEN 1 ELSE 0 END), 0)
              AS ordinary_returns,
            COALESCE(SUM(CASE WHEN type = 'late_night' THEN 1 ELSE 0 END), 0)
              AS late_night_returns,
            COALESCE(SUM(CASE WHEN type = 'home_going' THEN 1 ELSE 0 END), 0)
              AS home_going_returns
          FROM outings
          WHERE resident_id = ? AND returned_at IS NOT NULL
        ) AS outing_counts
        CROSS JOIN (
          SELECT COUNT(*) AS guest_stays
          FROM guest_stays
          WHERE host_resident_id = ?
        ) AS guest_counts
        CROSS JOIN (
          SELECT COUNT(*) AS unread
          FROM resident_notifications
          WHERE resident_id = ? AND read_at IS NULL
        ) AS unread_counts
        WHERE hall_settings.id = 'hall'
        """,
        (account.id, account.id, account.id, account.id),
    ).fetchone()
    unread = int(summary["unread"])
    open_rows = load_open_outing_rows(connection, account.id)
    live_permissions = load_live_permission_rows(connection, account.id)
    approved_rows = [row for row in live_permissions if row["status"] == "approved"]
    return ResidentHome(
        resident=HomeResident(
            full_name=account.full_name,
            enrolment_number=account.enrolment_number or "",
            course=account.course,
            room_label=account.room_label or "",
            block_name=account.block_name or "",
            presence=account.presence or "inside",
            hall_name=str(summary["hall_name"]),
            permissions_requested=int(summary["permissions_requested"]),
            permissions_rejected=int(summary["permissions_rejected"]),
            ordinary_returns=int(summary["ordinary_returns"]),
            late_night_returns=int(summary["late_night_returns"]),
            home_going_returns=int(summary["home_going_returns"]),
            guest_stays=int(summary["guest_stays"]),
        ),
        ordinary_outing_active=ordinary_window_is_open(connection, account.id, now, rows=open_rows),
        ordinary_hours=OrdinaryHours(
            summer_outing_start=str(summary["summer_outing_start"]),
            summer_outing_end=str(summary["summer_outing_end"]),
            winter_outing_start=str(summary["winter_outing_start"]),
            winter_outing_end=str(summary["winter_outing_end"]),
            summer_season_start=str(summary["summer_season_start"]),
            winter_season_start=str(summary["winter_season_start"]),
        ),
        hall_pass_outing_type=hall_pass_outing_type(
            connection,
            account.id,
            now,
            settings=summary,
            outing_rows=open_rows,
            permission_rows=approved_rows,
        ),
        current_outing=load_current_outing(connection, account.id, now, rows=open_rows),
        upcoming_outings=load_upcoming_outings(connection, account.id, now, rows=open_rows),
        active_permission=permission_from_row(live_permissions[0]) if live_permissions else None,
        recent_history=recent_history(connection, account.id),
        notifications_unread=unread > 0,
        notifications_unread_count=unread,
    )


@router.get("/me/history", response_model=HistoryList)
def resident_history(
    account: ResidentDep,
    connection: ConnectionDep,
    page: PageDep,
    kind: Annotated[HistoryKind | None, Query()] = None,
    on: Annotated[date | None, Query()] = None,
    from_day: Annotated[date | None, Query(alias="from")] = None,
    to_day: Annotated[date | None, Query(alias="to")] = None,
    cursor: Annotated[str | None, Query(max_length=200)] = None,
) -> HistoryList:
    limit = page.limit
    now = clock.utc_now()
    today = clock.hall_local_date(now)
    items = history_items(
        connection,
        account.id,
        now_text=clock.format_instant(now),
        today=today,
        kind=kind,
        on=on,
        from_day=from_day,
        to_day=to_day,
        after=decode_cursor(cursor) if cursor else None,
        limit=limit,
    )
    page_items = items[:limit]
    next_cursor = (
        encode_cursor(page_items[-1].ended_at, page_items[-1].id)
        if len(items) > limit
        else None
    )
    return HistoryList(items=page_items, next_cursor=next_cursor)


class ExpirePassedResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    plans_expired: int
    permissions_expired: int


@router.post("/me/expire-passed", response_model=ExpirePassedResult)
def expire_own_passed(account: ResidentDep, connection: ConnectionDep) -> ExpirePassedResult:
    now_text = clock.format_instant(clock.utc_now())
    plans = expire_passed_plans(connection, account.id, now_text)
    permissions = expire_passed_permissions(connection, now_text, resident_id=account.id)
    return ExpirePassedResult(plans_expired=plans, permissions_expired=permissions)
