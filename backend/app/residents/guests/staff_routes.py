"""Warden and provost guest-stay queue and payment; provost-only decisions."""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, Depends, Query
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

from app.shared.page import PageDep
from app.residents.guests.decisions import (
    DuplicateDecisionError,
    GuestStayNotFoundError,
    StayNotPendingError,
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
)
from app.residents.guests.payment_evidence import (
    clear_evidence,
    display_filename,
    download_name,
    load_evidence,
    read_limited_evidence,
    save_evidence,
    sniff_content_type,
)
from app.residents.guests.records import (
    GuestBucket,
    GuestStayBody,
    GuestStayPageBody,
    list_guest_stays,
    load_guest_stay,
    record_guest_stay,
)
from app.residents.notifications.records import record_decision
from app.shared import clock, push
from app.shared.auth.routes import ConnectionDep
from app.shared.errors import ApiError
from app.shared.schemas import DecisionRequest
from app.staff.office.routes import OfficeDep
from app.staff.register.routes import RegisterDep

router = APIRouter(prefix="/api/v1", tags=["Guest Stays"])


class PaymentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    payment_status: Literal["paid", "unpaid"]
    payment_note: str | None = Field(default=None, max_length=500)


def _payment_mutable(row) -> bool:
    return (
        row["arrived_at"] is None
        and row["departed_at"] is None
        and row["status"] in {"pending", "approved"}
    )


def _require_mutable_stay(connection, guest_stay_id: str):
    existing = connection.execute(
        """
        SELECT id, status, guest_name, arrived_at, departed_at,
               payment_evidence_uploaded_at
        FROM guest_stays
        WHERE id = ?
        """,
        (guest_stay_id,),
    ).fetchone()
    if existing is None:
        raise ApiError(404, "not_found", "That record was not found.")
    if not _payment_mutable(existing):
        raise ApiError(
            409,
            "payment_locked",
            "Payment cannot be changed after the guest has arrived or the stay is closed.",
        )
    return existing


@router.get("/guest-stays", response_model=GuestStayPageBody)
def list_guest_stays_staff(
    _account: RegisterDep,
    connection: ConnectionDep,
    page: PageDep,
    bucket: Annotated[GuestBucket | None, Query()] = None,
    include_terminal: Annotated[bool, Query()] = False,
    q: Annotated[str | None, Query(max_length=80)] = None,
    block_id: Annotated[str | None, Query()] = None,
) -> GuestStayPageBody:
    limit = page.limit
    offset = page.offset
    today = clock.hall_local_date(clock.utc_now())
    return list_guest_stays(
        connection,
        host_resident_id=None,
        limit=limit,
        offset=offset,
        today=today,
        bucket=bucket,
        include_terminal=include_terminal,
        q=q,
        block_id=block_id,
    )


@router.get("/guest-stays/{guest_stay_id}", response_model=GuestStayBody)
def get_guest_stay(
    guest_stay_id: str,
    _account: RegisterDep,
    connection: ConnectionDep,
) -> GuestStayBody:
    today = clock.hall_local_date(clock.utc_now())
    stay = load_guest_stay(connection, guest_stay_id, today=today)
    if stay is None:
        raise ApiError(404, "not_found", "That record was not found.")
    return stay


@router.get("/guest-stays/{guest_stay_id}/identity-document")
def read_guest_stay_identity(
    guest_stay_id: str,
    _account: OfficeDep,
    connection: ConnectionDep,
) -> dict:
    stay = load_guest_stay(connection, guest_stay_id, today=clock.hall_local_date(clock.utc_now()))
    if stay is None:
        raise ApiError(404, "not_found", "That record was not found.")
    meta = load_guest_identity(connection, guest_stay_id)
    if meta is None:
        raise missing_document()
    return meta.as_dict()


@router.get("/guest-stays/{guest_stay_id}/identity-document/file")
def download_guest_stay_identity(
    guest_stay_id: str,
    _account: OfficeDep,
    connection: ConnectionDep,
) -> Response:
    stay = load_guest_stay(connection, guest_stay_id, today=clock.hall_local_date(clock.utc_now()))
    if stay is None:
        raise ApiError(404, "not_found", "That record was not found.")
    loaded = load_guest_identity_file(connection, guest_stay_id)
    if loaded is None:
        raise missing_document()
    content, content_type = loaded
    return identity_file_response(content, content_type, guest_stay_id)


@router.post("/guest-stays/{guest_stay_id}/decision", response_model=GuestStayBody)
def decide_guest_stay(
    guest_stay_id: str,
    body: DecisionRequest,
    account: OfficeDep,
    connection: ConnectionDep,
    background_tasks: BackgroundTasks,
) -> GuestStayBody:
    now_text = clock.format_instant(clock.utc_now())
    existing = connection.execute(
        """
        SELECT id, status, arrived_at, guest_name, host_resident_id
        FROM guest_stays
        WHERE id = ?
        """,
        (guest_stay_id,),
    ).fetchone()
    if existing is None:
        raise ApiError(404, "not_found", "That record was not found.")
    if existing["status"] != "pending":
        raise ApiError(
            409,
            "not_pending",
            "Only a pending guest stay can be approved or rejected "
            f"(current status: {existing['status']}).",
        )
    if existing["arrived_at"] is not None and body.decision == "rejected":
        raise ApiError(
            409,
            "not_pending",
            "A guest stay cannot be rejected after the guest has arrived.",
        )
    if not identity_stored(connection, guest_stay_id):
        raise identity_required(DECISION_REQUIRED)
    try:
        status = apply_decision(
            connection,
            guest_stay_id=guest_stay_id,
            actor_user_id=account.id,
            role="provost",
            decision=body.decision,
            note=body.note,
            now_text=now_text,
        )
    except GuestStayNotFoundError as exc:
        raise ApiError(404, "not_found", "That record was not found.") from exc
    except StayNotPendingError as exc:
        raise ApiError(
            409,
            "not_pending",
            "Only a pending guest stay can be approved or rejected "
            f"(current status: {existing['status']}).",
        ) from exc
    except DuplicateDecisionError as exc:
        raise ApiError(409, "already_decided", str(exc)) from exc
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
        job = record_decision(
            connection,
            kind="guest_stay_decided",
            record_id=guest_stay_id,
            resident_id=existing["host_resident_id"],
            decision=status,
            now_text=now_text,
            what=f"guest stay for {existing['guest_name']}",
            noun="guest stay",
            by_name=account.full_name,
        )
        background_tasks.add_task(push.dispatch, [job])
    today = clock.hall_local_date(clock.utc_now())
    stay = load_guest_stay(connection, guest_stay_id, today=today)
    assert stay is not None
    return stay


@router.post("/guest-stays/{guest_stay_id}/payment", response_model=GuestStayBody)
def mark_guest_payment(
    guest_stay_id: str,
    body: PaymentRequest,
    account: RegisterDep,
    connection: ConnectionDep,
) -> GuestStayBody:
    now_text = clock.format_instant(clock.utc_now())
    _require_mutable_stay(connection, guest_stay_id)
    note = None if body.payment_note is None else body.payment_note.strip() or None
    if body.payment_status == "paid":
        if note is None:
            raise ApiError(
                422,
                "validation_error",
                "Payment note is required when marking paid.",
                field="payment_note",
            )
        updated = connection.execute(
            """
            UPDATE guest_stays
            SET
              payment_status = 'paid',
              payment_marked_by = ?,
              payment_marked_at = ?,
              payment_note = ?,
              updated_at = ?
            WHERE id = ?
              AND status IN ('pending', 'approved')
              AND arrived_at IS NULL
              AND departed_at IS NULL
            RETURNING id, guest_name
            """,
            (account.id, now_text, note, now_text, guest_stay_id),
        ).fetchone()
    else:
        updated = connection.execute(
            """
            UPDATE guest_stays
            SET
              payment_status = 'unpaid',
              payment_marked_by = NULL,
              payment_marked_at = NULL,
              payment_note = NULL,
              payment_evidence_path = NULL,
              payment_evidence_original_name = NULL,
              payment_evidence_content_type = NULL,
              payment_evidence_uploaded_at = NULL,
              payment_evidence_uploaded_by = NULL,
              updated_at = ?
            WHERE id = ?
              AND status IN ('pending', 'approved')
              AND arrived_at IS NULL
              AND departed_at IS NULL
            RETURNING id, guest_name
            """,
            (now_text, guest_stay_id),
        ).fetchone()
    if updated is None:
        raise ApiError(
            409,
            "payment_locked",
            "Payment cannot be changed after the guest has arrived or the stay is closed.",
        )
    if body.payment_status == "unpaid":
        clear_evidence(connection, guest_stay_id)
    record_guest_stay(
        connection,
        now_text,
        account.id,
        "guest_stay.payment_marked",
        guest_stay_id,
        f"{account.full_name} marked guest payment {body.payment_status} for {updated['guest_name']}.",
    )
    today = clock.hall_local_date(clock.utc_now())
    stay = load_guest_stay(connection, guest_stay_id, today=today)
    assert stay is not None
    return stay


@router.post(
    "/guest-stays/{guest_stay_id}/payment/evidence",
    response_model=GuestStayBody,
)
async def upload_guest_payment_evidence(
    guest_stay_id: str,
    account: RegisterDep,
    connection: ConnectionDep,
    evidence: Annotated[tuple[bytes, str | None], Depends(read_limited_evidence)],
) -> GuestStayBody:
    raw, filename = evidence
    existing = _require_mutable_stay(connection, guest_stay_id)
    content_type = sniff_content_type(raw)
    now_text = clock.format_instant(clock.utc_now())
    save_evidence(
        connection,
        guest_stay_id=guest_stay_id,
        content=raw,
        content_type=content_type,
        original_name=display_filename(filename),
        uploaded_by=account.id,
        now_text=now_text,
    )
    record_guest_stay(
        connection,
        now_text,
        account.id,
        "guest_stay.payment_evidence_uploaded",
        guest_stay_id,
        f"{account.full_name} uploaded payment evidence for {existing['guest_name']}.",
    )
    today = clock.hall_local_date(clock.utc_now())
    stay = load_guest_stay(connection, guest_stay_id, today=today)
    assert stay is not None
    return stay


@router.get("/guest-stays/{guest_stay_id}/payment/evidence")
def download_guest_payment_evidence(
    guest_stay_id: str,
    _account: RegisterDep,
    connection: ConnectionDep,
) -> Response:
    stay = connection.execute(
        "SELECT id FROM guest_stays WHERE id = ?",
        (guest_stay_id,),
    ).fetchone()
    if stay is None:
        raise ApiError(404, "not_found", "That record was not found.")
    loaded = load_evidence(connection, guest_stay_id)
    if loaded is None:
        raise ApiError(404, "not_found", "No payment evidence is stored for this stay.")
    content, content_type = loaded
    filename = download_name(guest_stay_id, content_type)
    return Response(
        content=content,
        media_type=content_type,
        headers={
            "Cache-Control": "private, no-store",
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


@router.delete(
    "/guest-stays/{guest_stay_id}/payment/evidence",
    response_model=GuestStayBody,
)
def clear_guest_payment_evidence(
    guest_stay_id: str,
    account: RegisterDep,
    connection: ConnectionDep,
) -> GuestStayBody:
    existing = _require_mutable_stay(connection, guest_stay_id)
    had_evidence = existing["payment_evidence_uploaded_at"] is not None or connection.execute(
        "SELECT 1 FROM guest_stay_payment_evidence WHERE guest_stay_id = ?",
        (guest_stay_id,),
    ).fetchone() is not None
    now_text = clock.format_instant(clock.utc_now())
    connection.execute(
        """
        UPDATE guest_stays
        SET
          payment_evidence_path = NULL,
          payment_evidence_original_name = NULL,
          payment_evidence_content_type = NULL,
          payment_evidence_uploaded_at = NULL,
          payment_evidence_uploaded_by = NULL,
          updated_at = ?
        WHERE id = ?
          AND status IN ('pending', 'approved')
          AND arrived_at IS NULL
          AND departed_at IS NULL
        """,
        (now_text, guest_stay_id),
    )
    clear_evidence(connection, guest_stay_id)
    if had_evidence:
        record_guest_stay(
            connection,
            now_text,
            account.id,
            "guest_stay.payment_evidence_cleared",
            guest_stay_id,
            f"{account.full_name} cleared payment evidence for {existing['guest_name']}.",
        )
    today = clock.hall_local_date(clock.utc_now())
    stay = load_guest_stay(connection, guest_stay_id, today=today)
    assert stay is not None
    return stay
