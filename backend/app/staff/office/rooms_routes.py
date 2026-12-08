"""Hall-office room routes."""

from __future__ import annotations

import json
import uuid
from typing import Annotated

from fastapi import APIRouter, Query

from app.shared import clock
from app.shared.audit import record_audit
from app.shared.auth.routes import ConnectionDep
from app.shared.db import INTEGRITY_ERRORS
from app.shared.errors import ApiError
from app.shared.page import PageDep
from app.staff.office.records import (
    Room,
    RoomCreate,
    RoomPage,
    RoomUpdate,
    list_rooms,
    row_to_room,
)
from app.staff.office.routes import OfficeDep

router = APIRouter(prefix="/api/v1/admin", tags=["Hall office"])


@router.get("/rooms", response_model=RoomPage)
def get_rooms(
    _account: OfficeDep,
    connection: ConnectionDep,
    page: PageDep,
    block_id: Annotated[str | None, Query()] = None,
    q: Annotated[str | None, Query()] = None,
) -> RoomPage:
    return list_rooms(
        connection,
        block_id=block_id,
        q=q,
        limit=page.limit,
        offset=page.offset,
    )


@router.post("/rooms", response_model=Room, status_code=201)
def create_room(
    body: RoomCreate,
    account: OfficeDep,
    connection: ConnectionDep,
) -> Room:
    number = body.number.strip()
    if not number:
        raise ApiError(
            422,
            "validation_error",
            "Number is required.",
            field="number",
        )
    room_id = str(uuid.uuid4())
    now_text = clock.format_instant(clock.utc_now())
    try:
        inserted = connection.execute(
            """
            INSERT INTO rooms (id, block_id, number, label, bed_count, is_active)
            SELECT ?, blocks.id, ?, blocks.code || '-' || ?, blocks.beds_per_room, 1
            FROM blocks
            WHERE blocks.id = ?
            RETURNING id, block_id, number, label, bed_count, is_active
            """,
            (room_id, number, number, body.block_id),
        ).fetchone()
    except INTEGRITY_ERRORS as exc:
        message = str(exc).lower()
        if "rooms_block_number" in message or "unique" in message or "rooms_label" in message:
            raise ApiError(
                409,
                "duplicate_room",
                "That number is already used in the block.",
            ) from exc
        raise
    if inserted is None:
        raise ApiError(404, "not_found", "That record was not found.")
    record_audit(
        connection,
        now_text,
        account.id,
        "room.created",
        "room",
        room_id,
        f"{account.full_name} created room {inserted['label']}.",
    )
    return row_to_room(inserted)


@router.patch("/rooms/{room_id}", response_model=Room)
def update_room(
    room_id: str,
    body: RoomUpdate,
    account: OfficeDep,
    connection: ConnectionDep,
) -> Room:
    row = connection.execute(
        """
        SELECT
          r.id, r.block_id, r.number, r.label, r.bed_count, r.is_active,
          b.code AS block_code,
          (SELECT COUNT(*) FROM residents res WHERE res.room_id = r.id) AS resident_count
        FROM rooms AS r
        JOIN blocks AS b ON b.id = r.block_id
        WHERE r.id = ?
        """,
        (room_id,),
    ).fetchone()
    if row is None:
        raise ApiError(404, "not_found", "That record was not found.")
    current = row_to_room(row)

    changes: dict[str, object] = {}
    for field_name in body.model_fields_set:
        value = getattr(body, field_name)
        if value is None:
            label = field_name.replace("_", " ").capitalize()
            raise ApiError(
                422,
                "validation_error",
                f"{label} is required.",
                field=field_name,
            )
        if field_name == "number":
            assert isinstance(value, str)
            value = value.strip()
            if not value:
                raise ApiError(
                    422,
                    "validation_error",
                    "Number is required.",
                    field="number",
                )
        if getattr(current, field_name) != value:
            changes[field_name] = value

    if not changes:
        return current

    resident_count = int(row["resident_count"])
    if changes.get("status") == "inactive" and resident_count > 0:
        raise ApiError(
            409,
            "room_in_use",
            "Residents are still assigned.",
        )

    if "bed_count" in changes:
        bed_count = int(changes["bed_count"])  # type: ignore[arg-type]
        if bed_count < resident_count:
            raise ApiError(
                409,
                "room_in_use",
                "Residents are still assigned.",
            )

    new_number = str(changes["number"]) if "number" in changes else current.number
    if "number" in changes:
        changes["label"] = f"{row['block_code']}-{new_number}"

    assignments: list[str] = []
    values: list[object] = []
    for key, value in changes.items():
        if key == "status":
            assignments.append("is_active = ?")
            values.append(1 if value == "active" else 0)
        else:
            assignments.append(f"{key} = ?")
            values.append(value)

    try:
        connection.execute(
            f"UPDATE rooms SET {', '.join(assignments)} WHERE id = ?",
            (*values, room_id),
        )
    except INTEGRITY_ERRORS as exc:
        message = str(exc).lower()
        if "rooms_block_number" in message or "unique" in message or "rooms_label" in message:
            raise ApiError(
                409,
                "duplicate_room",
                "That number is already used in the block.",
            ) from exc
        raise

    now_text = clock.format_instant(clock.utc_now())
    detail = json.dumps(
        {
            "before": {key: getattr(current, key) for key in changes if hasattr(current, key)},
            "after": changes,
        },
        sort_keys=True,
    )
    record_audit(
        connection,
        now_text,
        account.id,
        "room.updated",
        "room",
        room_id,
        f"{account.full_name} updated room {changes.get('label', current.label)}.",
        detail,
    )
    return current.model_copy(update=changes)
