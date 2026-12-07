"""Internal cron routes. Not for phone clients."""

from __future__ import annotations

import hashlib
import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Response
from fastapi.responses import JSONResponse

from app.shared.auth.routes import ConnectionDep
from app.shared.config import get_settings
from app.shared.errors import ApiError
from app.shared.late_notices import run_scheduled_maintenance

router = APIRouter(prefix="/api/v1/internal", tags=["Operations"])


def _cron_token_matches(presented: str) -> bool:
    expected = get_settings().internal_cron_token.strip()
    if not expected or not presented or any(character.isspace() for character in presented):
        return False
    return secrets.compare_digest(
        hashlib.sha256(presented.encode()).digest(),
        hashlib.sha256(expected.encode()).digest(),
    )


def internal_cron_caller(
    authorization: Annotated[str | None, Header()] = None,
    x_internal_cron_token: Annotated[str | None, Header()] = None,
) -> None:
    """Require INTERNAL_CRON_TOKEN via Bearer or X-Internal-Cron-Token."""
    presented = ""
    if x_internal_cron_token:
        presented = x_internal_cron_token
    elif authorization and authorization.lower().startswith("bearer "):
        presented = authorization.split(" ", 1)[1]
    if not _cron_token_matches(presented):
        raise ApiError(401, "unauthenticated", "Sign in again.")


CronDep = Annotated[None, Depends(internal_cron_caller)]


@router.post("/late-notices")
def post_late_notices(_auth: CronDep, connection: ConnectionDep) -> Response:
    """Scheduled maintenance: late guardian notices plus guest evidence retention."""
    result = run_scheduled_maintenance(connection)
    return JSONResponse(status_code=200, content=result)
