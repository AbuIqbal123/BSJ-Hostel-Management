"""A resident deletes the account she created."""

from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks
from fastapi.responses import Response
from pydantic import BaseModel, ConfigDict, Field

from app.residents.departure import end_residency, leave_message
from app.residents.home.routes import ResidentDep
from app.shared import push
from app.shared.auth.routes import ConnectionDep
from app.shared.auth.security import password_matches
from app.shared.errors import ApiError
from app.shared.push import PushJob

router = APIRouter(prefix="/api/v1", tags=["Resident"])

_WRONG_PASSWORD = "The current password is wrong."


class DeleteAccountRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    password: str = Field(min_length=1, max_length=200)


@router.post("/me/account/delete", status_code=204)
def delete_own_account(
    body: DeleteAccountRequest,
    account: ResidentDep,
    connection: ConnectionDep,
    background_tasks: BackgroundTasks,
) -> Response:
    if not password_matches(account.password_hash, body.password):
        raise ApiError(401, "unauthenticated", _WRONG_PASSWORD)
    jobs: list[PushJob] = []
    refusal = end_residency(
        connection,
        account.id,
        actor_user_id=account.id,
        kind="self",
        push_jobs=jobs,
    )
    if refusal is not None:
        status = 404 if refusal.code == "not_found" else 409
        raise ApiError(status, refusal.code, leave_message("self", refusal))
    background_tasks.add_task(push.dispatch, jobs)
    return Response(status_code=204)
