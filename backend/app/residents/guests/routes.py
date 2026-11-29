"""Guest stays the resident applies for on the phone."""

from __future__ import annotations

import re
import uuid
from datetime import date
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ConfigDict, Field

from app.shared.page import PageDep
from app.residents.guests.decisions import (
    DuplicateDecisionError,
    GuestStayNotFoundError,
    StayNotPendingError,
    active_roommate_user_ids,
    apply_decision,
)
from app.residents.guests.identity import (
    DECISION_REQUIRED,
    identity_file_response,
    identity_required,
    identity_stored,
    load_guest_identity,
    load_guest_identity_file,
    missing_document,
    not_editable,
    save_guest_identity,
)
from app.residents.guests.records import (
    GuestStayBody,
    GuestStayPageBody,
    earliest_start_date,
    inclusive_days,
    GuestPhase,
    list_awaiting_roommate_approval,
    list_guest_stays,
    load_guest_stay,
    record_guest_stay,
)
from app.residents.home.routes import ResidentDep
from app.residents.identity.documents import IdentityUpload, read_identity_upload
from app.residents.notifications.records import (
    record_decision,
    record_roommate_decision,
    record_roommate_requests,
    request_push,
)
from app.shared import clock, push
from app.shared.auth.routes import ConnectionDep
from app.shared.db import hall_settings
from app.shared.errors import ApiError
from app.shared.schemas import DecisionRequest

router = APIRouter(prefix="/api/v1", tags=["Guest Stays"])

_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_NOT_ROOMMATE = "Only a current roommate of the host can decide this guest stay."


class GuestStayCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    guest_name: str = Field(min_length=1, max_length=120)
    relation: str = Field(min_length=1, max_length=80)
    guest_start_date: str
    guest_end_date: str
    reason: str = Field(min_length=1, max_length=500)


class GuestStayUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    guest_name: str | None = Field(default=None, min_length=1, max_length=120)
    relation: str | None = Field(default=None, min_length=1, max_length=80)
    guest_start_date: str | None = None
    guest_end_date: str | None = None
    reason: str | None = Field(default=None, min_length=1, max_length=500)


def _parse_date(value: str, *, field: str) -> str:
    if not isinstance(value, str) or not _DATE.match(value):
        raise ApiError(
            422,
            "validation_error",
            f"Use a calendar date for {field}, such as 2026-10-02.",
        )
    try:
        date.fromisoformat(value)
    except ValueError:
        raise ApiError(
            422,
            "validation_error",
            f"Use a calendar date for {field}, such as 2026-10-02.",
        ) from None
    return value


def _validate_stay_window(
    connection,
    *,
    start: str,
    end: str,
    today: str,
) -> None:
    if end < start:
        raise ApiError(
            422,
            "validation_error",
            "The end date must be on or after the start date.",
        )
    settings = hall_settings(connection)
    earliest = earliest_start_date(today, int(settings["guest_min_lead_days"]))
    if start < earliest:
        raise ApiError(
            422,
            "validation_error",
            "The start date must be at least the hall lead time after today's hall date.",
        )
    days = inclusive_days(start, end)
    maximum = int(settings["guest_max_inclusive_days"])
    if days > maximum:
        raise ApiError(
            422,
            "validation_error",
            f"A guest stay must last from 1 to {maximum} days, counting the first and last day.",
        )


@router.get("/me/guest-stays", response_model=GuestStayPageBody)
def list_own_guest_stays(
    account: ResidentDep,
    connection: ConnectionDep,
    page: PageDep,
    when: GuestPhase | None = None,
) -> GuestStayPageBody:
    limit = page.limit
    offset = page.offset
    today = clock.hall_local_date(clock.utc_now())
    return list_guest_stays(
        connection,
        host_resident_id=account.id,
        limit=limit,
        offset=offset,
        today=today,
        phase=when,
    )


@router.get("/me/guest-stays/awaiting-my-approval", response_model=GuestStayPageBody)
def list_guest_stays_awaiting_my_approval(
    account: ResidentDep,
    connection: ConnectionDep,
    page: PageDep,
) -> GuestStayPageBody:
    today = clock.hall_local_date(clock.utc_now())
    return list_awaiting_roommate_approval(
        connection,
        roommate_user_id=account.id,
        limit=page.limit,
        offset=page.offset,
        today=today,
    )


@router.post("/me/guest-stays", status_code=201, response_model=GuestStayBody)
def submit_guest_stay(
    body: GuestStayCreate,
    account: ResidentDep,
    connection: ConnectionDep,
) -> GuestStayBody:
    start = _parse_date(body.guest_start_date, field="guest_start_date")
    end = _parse_date(body.guest_end_date, field="guest_end_date")
    now = clock.utc_now()
    today = clock.hall_local_date(now)
    _validate_stay_window(connection, start=start, end=end, today=today)
    stay_id = str(uuid.uuid4())
    now_text = clock.format_instant(now)
    guest_name = body.guest_name.strip()
    relation = body.relation.strip()
    reason = body.reason.strip()
    if not guest_name or not relation or not reason:
        raise ApiError(422, "validation_error", "Guest name, relation, and reason are required.")
    connection.execute(
        """
        INSERT INTO guest_stays (
          id, host_resident_id, guest_name, relation, guest_start_date, guest_end_date, reason,
          status, payment_status, payment_marked_by, payment_marked_at,
          decided_by, decided_at, decision_note,
          arrived_at, arrived_recorded_by, departed_at, departed_recorded_by,
          created_at, updated_at
        ) VALUES (
          ?, ?, ?, ?, ?, ?, ?,
          'pending', 'unpaid', NULL, NULL,
          NULL, NULL, NULL,
          NULL, NULL, NULL, NULL,
          ?, ?
        )
        """,
        (stay_id, account.id, guest_name, relation, start, end, reason, now_text, now_text),
    )
    record_guest_stay(
        connection,
        now_text,
        account.id,
        "guest_stay.submitted",
        stay_id,
        f"{account.full_name} applied for a guest stay for {guest_name}.",
    )
    stay = load_guest_stay(
        connection,
        stay_id,
        host_resident_id=account.id,
        today=today,
    )
    assert stay is not None
    return stay


@router.get("/me/guest-stays/{guest_stay_id}", response_model=GuestStayBody)
def get_own_guest_stay(
    guest_stay_id: str,
    account: ResidentDep,
    connection: ConnectionDep,
) -> GuestStayBody:
    today = clock.hall_local_date(clock.utc_now())
    stay = load_guest_stay(
        connection,
        guest_stay_id,
        host_resident_id=account.id,
        today=today,
    )
    if stay is None:
        raise ApiError(404, "not_found", "That record was not found.")
    return stay


@router.patch("/me/guest-stays/{guest_stay_id}", response_model=GuestStayBody)
def edit_guest_stay(
    guest_stay_id: str,
    body: GuestStayUpdate,
    account: ResidentDep,
    connection: ConnectionDep,
) -> GuestStayBody:
    today = clock.hall_local_date(clock.utc_now())
    row = connection.execute(
        """
        SELECT
          id, host_resident_id, status, guest_name, relation, guest_start_date, guest_end_date,
          reason, payment_status, arrived_at, departed_at
        FROM guest_stays
        WHERE id = ?
        """,
        (guest_stay_id,),
    ).fetchone()
    if row is None or row["host_resident_id"] != account.id:
        raise ApiError(404, "not_found", "That record was not found.")
    if row["arrived_at"] is not None:
        raise ApiError(
            409,
            "not_editable",
            "The guest has already arrived, so this stay cannot be edited.",
        )
    if row["status"] != "pending":
        raise ApiError(
            409,
            "not_editable",
            "Only a pending guest stay can be changed.",
        )

    provided = body.model_fields_set
    if not provided:
        raise ApiError(422, "validation_error", "Send at least one field to edit.")

    required = {"guest_name", "relation", "guest_start_date", "guest_end_date", "reason"}
    missing = required - provided
    if missing:
        raise ApiError(
            422,
            "validation_error",
            "Send guest_name, relation, guest_start_date, guest_end_date, and reason.",
        )
    guest_name = (body.guest_name or "").strip()
    relation = (body.relation or "").strip()
    reason = (body.reason or "").strip()
    if not guest_name or not relation or not reason:
        raise ApiError(
            422,
            "validation_error",
            "Guest name, relation, and reason are required.",
        )
    start = _parse_date(body.guest_start_date or "", field="guest_start_date")
    end = _parse_date(body.guest_end_date or "", field="guest_end_date")
    _validate_stay_window(connection, start=start, end=end, today=today)

    now_text = clock.format_instant(clock.utc_now())
    updated = connection.execute(
        """
        UPDATE guest_stays
        SET
          guest_name = ?,
          relation = ?,
          guest_start_date = ?,
          guest_end_date = ?,
          reason = ?,
          updated_at = ?
        WHERE id = ?
          AND host_resident_id = ?
          AND status = 'pending'
          AND arrived_at IS NULL
        RETURNING id, guest_name
        """,
        (
            guest_name,
            relation,
            start,
            end,
            reason,
            now_text,
            guest_stay_id,
            account.id,
        ),
    ).fetchone()
    if updated is None:
        current = connection.execute(
            "SELECT status, arrived_at FROM guest_stays WHERE id = ?",
            (guest_stay_id,),
        ).fetchone()
        assert current is not None
        if current["arrived_at"] is not None:
            raise ApiError(
                409,
                "not_editable",
                "The guest has already arrived, so this stay cannot be edited.",
            )
        raise ApiError(
            409,
            "not_editable",
            "Only a pending guest stay can be changed.",
        )
    record_guest_stay(
        connection,
        now_text,
        account.id,
        "guest_stay.edited",
        guest_stay_id,
        f"{account.full_name} edited a guest stay for {updated['guest_name']}.",
    )
    stay = load_guest_stay(
        connection,
        guest_stay_id,
        host_resident_id=account.id,
        today=today,
    )
    assert stay is not None
    return stay


@router.post("/me/guest-stays/{guest_stay_id}/cancel", response_model=GuestStayBody)
def cancel_guest_stay(
    guest_stay_id: str,
    account: ResidentDep,
    connection: ConnectionDep,
) -> GuestStayBody:
    today = clock.hall_local_date(clock.utc_now())
    row = connection.execute(
        "SELECT host_resident_id FROM guest_stays WHERE id = ?",
        (guest_stay_id,),
    ).fetchone()
    if row is None or row["host_resident_id"] != account.id:
        raise ApiError(404, "not_found", "That record was not found.")
    now_text = clock.format_instant(clock.utc_now())
    # Cancelled rows must have no decision fields (database CHECK).
    updated = connection.execute(
        """
        UPDATE guest_stays
        SET
          status = 'cancelled',
          decided_by = NULL,
          decided_at = NULL,
          decision_note = NULL,
          updated_at = ?
        WHERE id = ?
          AND host_resident_id = ?
          AND status IN ('pending', 'approved')
          AND arrived_at IS NULL
        RETURNING id, guest_name
        """,
        (now_text, guest_stay_id, account.id),
    ).fetchone()
    if updated is None:
        current = connection.execute(
            "SELECT status, arrived_at FROM guest_stays WHERE id = ?",
            (guest_stay_id,),
        ).fetchone()
        assert current is not None
        if current["arrived_at"] is not None:
            raise ApiError(
                409,
                "not_cancellable",
                "The guest has already arrived, so this stay cannot be cancelled.",
            )
        raise ApiError(
            409,
            "not_cancellable",
            "Only a pending or approved guest stay can be cancelled "
            f"(current status: {current['status']}).",
        )
    record_guest_stay(
        connection,
        now_text,
        account.id,
        "guest_stay.cancelled",
        guest_stay_id,
        f"{account.full_name} cancelled a guest stay for {updated['guest_name']}.",
    )
    stay = load_guest_stay(
        connection,
        guest_stay_id,
        host_resident_id=account.id,
        today=today,
    )
    assert stay is not None
    return stay


def _announce_submitted(
    connection,
    background_tasks: BackgroundTasks,
    *,
    stay_id: str,
    host_id: str,
    host_name: str,
    room_label: str | None,
    guest_name: str,
    start: str,
    end: str,
    now_text: str,
) -> None:
    """Tell staff and roommates once, when the identity document first lands."""
    jobs = [
        request_push(
            kind="guest_stay_requested",
            record_id=stay_id,
            resident_id=host_id,
            resident_name=host_name,
            room_label=room_label,
            what=f"a guest stay for {guest_name}",
        )
    ]
    roommates = active_roommate_user_ids(connection, host_id)
    if roommates:
        jobs.extend(
            record_roommate_requests(
                connection,
                record_id=stay_id,
                roommate_user_ids=roommates,
                guest_name=guest_name,
                guest_start_date=start,
                guest_end_date=end,
                now_text=now_text,
            )
        )
    background_tasks.add_task(push.dispatch, jobs)


def _host_stay(connection, guest_stay_id: str, host_id: str):
    row = connection.execute(
        """
        SELECT
          id, host_resident_id, status, arrived_at, departed_at,
          guest_name, guest_start_date, guest_end_date
        FROM guest_stays
        WHERE id = ?
        """,
        (guest_stay_id,),
    ).fetchone()
    if row is None or row["host_resident_id"] != host_id:
        raise ApiError(404, "not_found", "That record was not found.")
    return row


@router.post("/me/guest-stays/{guest_stay_id}/identity-document")
async def upload_guest_identity_document(
    guest_stay_id: str,
    upload: Annotated[IdentityUpload, Depends(read_identity_upload)],
    account: ResidentDep,
    connection: ConnectionDep,
    background_tasks: BackgroundTasks,
) -> JSONResponse:
    row = _host_stay(connection, guest_stay_id, account.id)
    if (
        row["status"] not in {"pending", "approved"}
        or row["arrived_at"] is not None
        or row["departed_at"] is not None
    ):
        raise not_editable()
    now_text = clock.format_instant(clock.utc_now())
    created = save_guest_identity(
        connection,
        guest_stay_id=guest_stay_id,
        upload=upload,
        uploaded_by=account.id,
        now_text=now_text,
    )
    if created and row["status"] == "pending":
        _announce_submitted(
            connection,
            background_tasks,
            stay_id=guest_stay_id,
            host_id=account.id,
            host_name=account.full_name,
            room_label=account.room_label,
            guest_name=row["guest_name"],
            start=row["guest_start_date"],
            end=row["guest_end_date"],
            now_text=now_text,
        )
    meta = load_guest_identity(connection, guest_stay_id)
    assert meta is not None
    return JSONResponse(status_code=201 if created else 200, content=meta.as_dict())


@router.get("/me/guest-stays/{guest_stay_id}/identity-document")
def read_guest_identity_document(
    guest_stay_id: str,
    account: ResidentDep,
    connection: ConnectionDep,
) -> dict:
    _host_stay(connection, guest_stay_id, account.id)
    meta = load_guest_identity(connection, guest_stay_id)
    if meta is None:
        raise missing_document()
    return meta.as_dict()


@router.get("/me/guest-stays/{guest_stay_id}/identity-document/file")
def download_guest_identity_document(
    guest_stay_id: str,
    account: ResidentDep,
    connection: ConnectionDep,
) -> Response:
    _host_stay(connection, guest_stay_id, account.id)
    loaded = load_guest_identity_file(connection, guest_stay_id)
    if loaded is None:
        raise missing_document()
    content, content_type = loaded
    return identity_file_response(content, content_type, guest_stay_id)


def _pending_message(status: str) -> str:
    return (
        "Only a pending guest stay can be approved or rejected "
        f"(current status: {status})."
    )


def _settled_by_name(connection, guest_stay_id: str, actor_name: str, status: str) -> str:
    if status != "approved":
        return actor_name
    row = connection.execute(
        """
        SELECT users.full_name
        FROM guest_stays
        JOIN users ON users.id = guest_stays.decided_by
        WHERE guest_stays.id = ?
        """,
        (guest_stay_id,),
    ).fetchone()
    if row is None:
        return actor_name
    return row["full_name"]


@router.post(
    "/me/guest-stays/{guest_stay_id}/roommate-decision",
    response_model=GuestStayBody,
)
def decide_guest_stay_as_roommate(
    guest_stay_id: str,
    body: DecisionRequest,
    account: ResidentDep,
    connection: ConnectionDep,
    background_tasks: BackgroundTasks,
) -> GuestStayBody:
    now_text = clock.format_instant(clock.utc_now())
    existing = connection.execute(
        """
        SELECT
          guest_stays.id,
          guest_stays.status,
          guest_stays.host_resident_id,
          guest_stays.guest_name,
          guest_stays.guest_start_date,
          guest_stays.guest_end_date,
          host.full_name AS host_name
        FROM guest_stays
        JOIN users AS host ON host.id = guest_stays.host_resident_id
        WHERE guest_stays.id = ?
        """,
        (guest_stay_id,),
    ).fetchone()
    if existing is None:
        raise ApiError(404, "not_found", "That record was not found.")
    roommates = active_roommate_user_ids(connection, existing["host_resident_id"])
    if account.id not in roommates:
        raise ApiError(403, "forbidden", _NOT_ROOMMATE)
    if existing["status"] != "pending":
        raise ApiError(409, "not_pending", _pending_message(existing["status"]))
    if not identity_stored(connection, guest_stay_id):
        raise identity_required(DECISION_REQUIRED)
    try:
        status = apply_decision(
            connection,
            guest_stay_id=guest_stay_id,
            actor_user_id=account.id,
            role="roommate",
            decision=body.decision,
            note=body.note,
            now_text=now_text,
        )
    except GuestStayNotFoundError as exc:
        raise ApiError(404, "not_found", "That record was not found.") from exc
    except StayNotPendingError as exc:
        raise ApiError(409, "not_pending", _pending_message(existing["status"])) from exc
    except DuplicateDecisionError as exc:
        raise ApiError(409, "already_decided", str(exc)) from exc
    jobs = record_roommate_decision(
        connection,
        record_id=guest_stay_id,
        host_resident_id=existing["host_resident_id"],
        host_name=existing["host_name"],
        actor_user_id=account.id,
        actor_name=account.full_name,
        decision=body.decision,
        guest_name=existing["guest_name"],
        guest_start_date=existing["guest_start_date"],
        guest_end_date=existing["guest_end_date"],
        now_text=now_text,
    )
    if status in {"approved", "rejected"}:
        verb = "approved" if status == "approved" else "rejected"
        record_guest_stay(
            connection,
            now_text,
            account.id,
            f"guest_stay.{verb}",
            guest_stay_id,
            f"{account.full_name} {verb} a guest stay for {existing['guest_name']}.",
        )
        jobs.append(
            record_decision(
                connection,
                kind="guest_stay_decided",
                record_id=guest_stay_id,
                resident_id=existing["host_resident_id"],
                decision=status,
                now_text=now_text,
                what=f"guest stay for {existing['guest_name']}",
                noun="guest stay",
                by_name=_settled_by_name(connection, guest_stay_id, account.full_name, status),
            )
        )
    background_tasks.add_task(push.dispatch, jobs)
    today = clock.hall_local_date(clock.utc_now())
    stay = load_guest_stay(connection, guest_stay_id, today=today)
    assert stay is not None
    return stay
