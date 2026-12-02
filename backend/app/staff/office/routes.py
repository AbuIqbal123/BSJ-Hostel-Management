"""Hall office routes, plus shared staff role dependencies."""

from __future__ import annotations

import json
import sqlite3
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.shared import clock
from app.shared.audit import record_audit
from app.shared.auth.roles import PROVOST, REGISTER, SETTINGS, require_roles
from app.shared.auth.routes import Account, ConnectionDep
from app.shared.errors import ApiError
from app.staff.office.records import (
    DIGEST_PLACEHOLDERS,
    LATE_PLACEHOLDERS,
    PERMISSION_SMS_PLACEHOLDERS,
    RETURN_PLACEHOLDERS,
    THIRD_LATE_PLACEHOLDERS,
    HallNotifications,
    HallNotificationsUpdate,
    HallSettings,
    HallSettingsUpdate,
    apply_patch,
    load_notifications,
    load_settings,
    month_day_exists,
    normalize_office_phones,
    template_keeps_placeholders,
)

router = APIRouter(prefix="/api/v1/admin", tags=["Hall office"])


office_account = require_roles(REGISTER)
settings_account = require_roles(SETTINGS)
provost_account = require_roles(PROVOST)

OfficeDep = Annotated[Account, Depends(office_account)]
SettingsDep = Annotated[Account, Depends(settings_account)]
ProvostDep = Annotated[Account, Depends(provost_account)]


def _require_hours_order(merged: HallSettings) -> None:
    if not (merged.summer_outing_end > merged.summer_outing_start):
        raise ApiError(
            422,
            "validation_error",
            "Summer outing end must be after the start.",
            field="summer_outing_end",
        )
    if not (merged.winter_outing_end > merged.winter_outing_start):
        raise ApiError(
            422,
            "validation_error",
            "Winter outing end must be after the start.",
            field="winter_outing_end",
        )


def _require_distinct_seasons(merged: HallSettings) -> None:
    if merged.summer_season_start == merged.winter_season_start:
        raise ApiError(
            422,
            "validation_error",
            "Summer and winter season starts must differ.",
            field="winter_season_start",
        )


_TEMPLATE_RULES = (
    ("late_sms_template", LATE_PLACEHOLDERS, "Late SMS template must keep the listed placeholders."),
    (
        "return_sms_template",
        RETURN_PLACEHOLDERS,
        "Return SMS template must keep the listed placeholders.",
    ),
    (
        "third_late_sms_template",
        THIRD_LATE_PLACEHOLDERS,
        "Third-late SMS template must keep the listed placeholders.",
    ),
    (
        "permission_approved_sms_template",
        PERMISSION_SMS_PLACEHOLDERS,
        "Permission SMS template must keep the listed placeholders.",
    ),
    (
        "guest_digest_sms_template",
        DIGEST_PLACEHOLDERS,
        "Guest digest SMS template must keep the listed placeholders.",
    ),
)


def _require_sms_placeholders(
    merged: HallNotifications, changes: dict[str, object]
) -> None:
    for field, placeholders, message in _TEMPLATE_RULES:
        if field in changes and not template_keeps_placeholders(
            getattr(merged, field), placeholders
        ):
            raise ApiError(422, "validation_error", message, field=field)
    if "academic_year_start" in changes and not month_day_exists(merged.academic_year_start):
        raise ApiError(
            422,
            "validation_error",
            "Academic year start must be a real day, such as 07-01.",
            field="academic_year_start",
        )


def _save_hall_patch(
    connection: sqlite3.Connection,
    account: Account,
    current: BaseModel,
    changes: dict[str, object],
    summary: str,
) -> None:
    now_text = clock.format_instant(clock.utc_now())
    assignments = ", ".join(f"{key} = ?" for key in changes)
    values = [
        "\n".join(value) if isinstance(value, list) else value for value in changes.values()
    ]
    connection.execute(
        f"""
        UPDATE hall_settings
        SET {assignments}, updated_at = ?
        WHERE id = 'hall'
        """,
        (*values, now_text),
    )
    detail = json.dumps(
        {"before": {key: getattr(current, key) for key in changes}, "after": changes},
        sort_keys=True,
    )
    record_audit(
        connection,
        now_text,
        account.id,
        "settings.updated",
        "settings",
        "hall",
        summary,
        detail,
    )


@router.get("/settings", response_model=HallSettings)
def get_settings(_account: SettingsDep, connection: ConnectionDep) -> HallSettings:
    return load_settings(connection)


@router.patch("/settings", response_model=HallSettings)
def update_settings(
    body: HallSettingsUpdate,
    account: SettingsDep,
    connection: ConnectionDep,
) -> HallSettings:
    current = load_settings(connection)
    merged, changes = apply_patch(current, body)
    if not changes:
        return current

    _require_hours_order(merged)
    _require_distinct_seasons(merged)

    _save_hall_patch(
        connection, account, current, changes, f"{account.full_name} updated hall settings."
    )
    return load_settings(connection)


@router.get("/notifications", response_model=HallNotifications)
def get_notifications(
    _account: SettingsDep, connection: ConnectionDep
) -> HallNotifications:
    return load_notifications(connection)


@router.patch("/notifications", response_model=HallNotifications)
def update_notifications(
    body: HallNotificationsUpdate,
    account: SettingsDep,
    connection: ConnectionDep,
) -> HallNotifications:
    if "office_sms_phones" in body.model_fields_set and body.office_sms_phones is not None:
        body.office_sms_phones = normalize_office_phones(body.office_sms_phones)
    current = load_notifications(connection)
    merged, changes = apply_patch(current, body)
    if not changes:
        return current

    _require_sms_placeholders(merged, changes)

    _save_hall_patch(
        connection,
        account,
        current,
        changes,
        f"{account.full_name} updated hall notification templates.",
    )
    return load_notifications(connection)
