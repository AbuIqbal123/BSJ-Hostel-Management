"""Gate guest lists, occupancy, arrival, and departure."""

from __future__ import annotations

import sqlite3
from typing import Annotated, Literal

from fastapi import APIRouter, Query
from pydantic import BaseModel, ConfigDict

from app.shared.page import PageDep
from app.residents.guests.decisions import depart_guest_stay, stamp_guest_arrival
from app.residents.guests.identity import ARRIVAL_REQUIRED, identity_required
from app.residents.guests.records import (
    derive_bucket,
    record_guest_stay,
)
from app.shared import clock
from app.shared.like import like_contains
from app.shared.auth.routes import ConnectionDep
from app.shared.errors import ApiError
from app.staff.gate.routes import GateDep

router = APIRouter(prefix="/api/v1/gate", tags=["Gate"])

GateGuestBucket = Literal["expected", "in_hall"]


class GateGuestCard(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    guest_name: str
    host_name: str
    host_room_label: str
    guest_start_date: str
    guest_end_date: str
    payment_status: Literal["unpaid", "paid"]
    bucket: str


class GateGuestList(BaseModel):
    model_config = ConfigDict(extra="forbid")
    items: list[GateGuestCard]
    total: int
    limit: int
    offset: int


class GateOccupancy(BaseModel):
    model_config = ConfigDict(extra="forbid")
    guests_in_hall_count: int
    guests_should_have_left_count: int


class GuestArrivalResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    guest_name: str
    host_name: str
    host_room_label: str
    recorded_at: str
    recorded_by: str
    arrival_time: str
    message: str


class GuestDepartureResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    guest_name: str
    host_name: str
    host_room_label: str
    recorded_at: str
    recorded_by: str
    departure_time: str
    message: str


def guests_in_hall_count(connection: sqlite3.Connection) -> int:
    row = connection.execute(
        """
        SELECT COUNT(*) AS n
        FROM guest_stays
        WHERE arrived_at IS NOT NULL AND departed_at IS NULL
        """
    ).fetchone()
    return int(row["n"])


def guests_should_have_left_count(connection: sqlite3.Connection, today: str) -> int:
    row = connection.execute(
        """
        SELECT COUNT(*) AS n
        FROM guest_stays
        WHERE arrived_at IS NOT NULL
          AND departed_at IS NULL
          AND guest_end_date < ?
        """,
        (today,),
    ).fetchone()
    return int(row["n"])


def _host_fields(connection: sqlite3.Connection, guest_stay_id: str) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT
          guest_stays.id,
          guest_stays.guest_name,
          guest_stays.status,
          guest_stays.payment_status,
          guest_stays.guest_start_date,
          guest_stays.guest_end_date,
          guest_stays.arrived_at,
          guest_stays.departed_at,
          host.full_name AS host_name,
          rooms.label AS host_room_label,
          EXISTS (
            SELECT 1 FROM guest_stay_identity_documents
            WHERE guest_stay_id = guest_stays.id
          ) AS has_identity
        FROM guest_stays
        JOIN users AS host ON host.id = guest_stays.host_resident_id
        JOIN residents ON residents.user_id = guest_stays.host_resident_id
        JOIN rooms ON rooms.id = residents.room_id
        WHERE guest_stays.id = ?
        """,
        (guest_stay_id,),
    ).fetchone()


@router.get("/occupancy", response_model=GateOccupancy)
def gate_occupancy(
    _account: GateDep,
    connection: ConnectionDep,
) -> GateOccupancy:
    today = clock.hall_local_date(clock.utc_now())
    row = connection.execute(
        """
        SELECT
          COUNT(*) AS in_hall,
          COALESCE(SUM(CASE WHEN guest_end_date < ? THEN 1 ELSE 0 END), 0) AS should_have_left
        FROM guest_stays
        WHERE arrived_at IS NOT NULL AND departed_at IS NULL
        """,
        (today,),
    ).fetchone()
    return GateOccupancy(
        guests_in_hall_count=int(row["in_hall"]),
        guests_should_have_left_count=int(row["should_have_left"]),
    )


@router.get("/guests", response_model=GateGuestList)
def gate_guests(
    _account: GateDep,
    connection: ConnectionDep,
    bucket: Annotated[GateGuestBucket, Query()],
    page: PageDep,
    payment_status: Annotated[Literal["paid", "unpaid"] | None, Query()] = None,
    q: Annotated[str | None, Query(max_length=80)] = None,
) -> GateGuestList:
    limit = page.limit
    offset = page.offset
    today = clock.hall_local_date(clock.utc_now())
    clauses = ["guest_stays.status = 'approved'"]
    params: list[object] = []
    if bucket == "expected":
        # Timing only: approved stay within dates, not yet arrived.
        # (Payment is not required for the expected list; card bucket stays "expected".)
        clauses.append("guest_stays.arrived_at IS NULL")
        clauses.append("guest_stays.departed_at IS NULL")
        clauses.append("guest_stays.guest_start_date <= ?")
        clauses.append("? <= guest_stays.guest_end_date")
        params.extend([today, today])
    else:
        # Dining set: arrived and not departed (includes should_have_left).
        clauses.append("guest_stays.arrived_at IS NOT NULL")
        clauses.append("guest_stays.departed_at IS NULL")
    if payment_status is not None:
        clauses.append("guest_stays.payment_status = ?")
        params.append(payment_status)
    term = (q or "").strip()
    if term:
        clauses.append(
            """(
              guest_stays.guest_name LIKE ? ESCAPE '\\'
              OR host.full_name LIKE ? ESCAPE '\\'
              OR rooms.label LIKE ? ESCAPE '\\'
            )"""
        )
        pattern = like_contains(term)
        params.extend([pattern, pattern, pattern])
    where = " AND ".join(clauses)
    from_sql = """
        FROM guest_stays
        JOIN users AS host ON host.id = guest_stays.host_resident_id
        JOIN residents ON residents.user_id = guest_stays.host_resident_id
        JOIN rooms ON rooms.id = residents.room_id
    """
    count_from = from_sql if term else "FROM guest_stays"
    rows = connection.execute(
        f"""
        WITH counted AS (
          SELECT COUNT(*) AS _total {count_from} WHERE {where}
        ),
        paged AS (
          SELECT
            guest_stays.id,
            guest_stays.guest_name,
            guest_stays.status,
            guest_stays.payment_status,
            guest_stays.guest_start_date,
            guest_stays.guest_end_date,
            guest_stays.arrived_at,
            guest_stays.departed_at,
            host.full_name AS host_name,
            rooms.label AS host_room_label
          {from_sql}
          WHERE {where}
          ORDER BY guest_stays.guest_start_date, guest_stays.guest_name, guest_stays.id
          LIMIT ? OFFSET ?
        )
        SELECT counted._total, paged.*
        FROM counted
        LEFT JOIN paged ON 1=1
        """,
        [*params, *params, limit, offset],
    ).fetchall()
    total = int(rows[0]["_total"]) if rows else 0
    items: list[GateGuestCard] = []
    for row in rows:
        if row["id"] is None:
            continue
        if bucket == "expected":
            card_bucket = "expected"
        else:
            card_bucket = derive_bucket(
                status=row["status"],
                payment_status=row["payment_status"],
                start_date=row["guest_start_date"],
                end_date=row["guest_end_date"],
                arrived_at=row["arrived_at"],
                departed_at=row["departed_at"],
                today=today,
            )
        items.append(
            GateGuestCard(
                id=row["id"],
                guest_name=row["guest_name"],
                host_name=row["host_name"],
                host_room_label=row["host_room_label"],
                guest_start_date=row["guest_start_date"],
                guest_end_date=row["guest_end_date"],
                payment_status=row["payment_status"],
                bucket=card_bucket,
            )
        )
    return GateGuestList(items=items, total=total, limit=limit, offset=offset)


@router.post("/guests/{guest_stay_id}/arrival", response_model=GuestArrivalResult)
def record_guest_arrival(
    guest_stay_id: str,
    account: GateDep,
    connection: ConnectionDep,
) -> GuestArrivalResult:
    row = _host_fields(connection, guest_stay_id)
    if row is None:
        raise ApiError(404, "not_found", "That record was not found.")
    today = clock.hall_local_date(clock.utc_now())
    if row["status"] != "approved" or row["arrived_at"] is not None:
        raise ApiError(
            409,
            "guest_not_expected",
            "That guest is not expected for arrival today.",
        )
    if not row["has_identity"]:
        raise identity_required(ARRIVAL_REQUIRED)
    if not (row["guest_start_date"] <= today <= row["guest_end_date"]):
        raise ApiError(
            409,
            "guest_not_expected",
            "That guest is not expected for arrival today.",
        )
    if row["payment_status"] != "paid":
        raise ApiError(
            409,
            "payment_required",
            "Payment must be marked before this guest can enter.",
        )
    now_text = clock.format_instant(clock.utc_now())
    updated = stamp_guest_arrival(
        connection,
        guest_stay_id=guest_stay_id,
        arrived_at=now_text,
        arrived_recorded_by=account.id,
        updated_at=now_text,
    )
    if updated is None:
        raise ApiError(
            409,
            "guest_not_expected",
            "That guest is not expected for arrival today.",
        )
    record_guest_stay(
        connection,
        now_text,
        account.id,
        "guest_stay.arrived",
        guest_stay_id,
        f"{account.full_name} recorded arrival for {updated['guest_name']}.",
    )
    return GuestArrivalResult(
        guest_name=row["guest_name"],
        host_name=row["host_name"],
        host_room_label=row["host_room_label"],
        recorded_at=now_text,
        recorded_by=account.full_name,
        arrival_time=now_text,
        message="The guest is now in the hall.",
    )


@router.post("/guests/{guest_stay_id}/departure", response_model=GuestDepartureResult)
def record_guest_departure(
    guest_stay_id: str,
    account: GateDep,
    connection: ConnectionDep,
) -> GuestDepartureResult:
    row = _host_fields(connection, guest_stay_id)
    if row is None:
        raise ApiError(404, "not_found", "That record was not found.")
    if (
        row["arrived_at"] is None
        or row["departed_at"] is not None
        or row["status"] not in {"approved", "pending"}
    ):
        raise ApiError(
            409,
            "guest_not_in_hall",
            "That guest is not currently in the hall.",
        )
    now_text = clock.format_instant(clock.utc_now())
    updated = depart_guest_stay(
        connection,
        guest_stay_id=guest_stay_id,
        departed_at=now_text,
        departed_recorded_by=account.id,
        updated_at=now_text,
    )
    if updated is None:
        raise ApiError(
            409,
            "guest_not_in_hall",
            "That guest is not currently in the hall.",
        )
    record_guest_stay(
        connection,
        now_text,
        account.id,
        "guest_stay.departed",
        guest_stay_id,
        f"{account.full_name} recorded departure for {updated['guest_name']}.",
    )
    return GuestDepartureResult(
        guest_name=row["guest_name"],
        host_name=row["host_name"],
        host_room_label=row["host_room_label"],
        recorded_at=now_text,
        recorded_by=account.full_name,
        departure_time=now_text,
        message="The guest has left the hall.",
    )
