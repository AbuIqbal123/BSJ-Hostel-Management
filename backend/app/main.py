"""API process.

backend/openapi.yaml is the HTTP contract and is what /docs shows.
docs/api/api.md is the same contract, rendered for reading.
A route registered on this app must already be in that file.
Paths in the file may exist before they are implemented.
"""

from __future__ import annotations

import json
import os
import sqlite3

import turso_serverless
from contextlib import asynccontextmanager
from pathlib import Path

import yaml
from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from pydantic import BaseModel

from app.shared.config import get_settings, is_hosted
from app.shared.db import commit_request
from app.shared.errors import (
    INTERNAL,
    NOT_FOUND,
    ApiError,
    api_error_handler,
    error_content,
    http_exception_handler,
    unhandled_exception_handler,
    validation_error_handler,
)
from app.shared.observability import init_observability
from app.shared.request_context import RequestContext, current_request_id
from app.shared.migrate import MIGRATIONS, SCHEMA_VERSION, applied_migrations, migrate
from app.shared.auth.routes import router as auth_router
from app.shared.devices.routes import router as devices_router
from app.residents.home.routes import router as home_router
from app.residents.account_routes import router as account_router
from app.residents.notifications.routes import router as notifications_router
from app.residents.hall_pass.routes import router as hall_pass_router
from app.residents.identity.routes import router as identity_router
from app.residents.guests.routes import router as guests_router
from app.residents.guests.staff_routes import router as guest_staff_router
from app.residents.outings.routes import router as outings_router
from app.residents.permissions.routes import router as permissions_router
from app.staff.register.routes import router as register_router
from app.staff.register.notification_routes import router as staff_notifications_router
from app.staff.register.permission_routes import router as permission_queue_router
from app.staff.gate.routes import router as gate_router
from app.staff.gate.guest_routes import router as gate_guests_router
from app.staff.office.routes import router as office_router
from app.staff.office.blocks_routes import router as office_blocks_router
from app.staff.office.rooms_routes import router as office_rooms_router
from app.staff.office.destinations_routes import router as office_destinations_router
from app.staff.office.residents_routes import router as office_residents_router
from app.staff.office.identity_routes import router as office_identity_router
from app.staff.office.staff_routes import router as office_staff_router
from app.staff.office.password_routes import router as office_password_router
from app.staff.office.audit_routes import router as office_audit_router
from app.staff.office.sms_routes import router as office_sms_router
from app.staff.office.export_routes import router as office_export_router
from app.shared.internal_routes import router as internal_router

SPEC_PATH = Path(__file__).resolve().parent.parent / "openapi.yaml"
DOCUMENTATION_PATHS = {"/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"}
ROUTERS = (
    auth_router,
    devices_router,
    home_router,
    account_router,
    notifications_router,
    hall_pass_router,
    identity_router,
    guests_router,
    guest_staff_router,
    outings_router,
    permissions_router,
    register_router,
    staff_notifications_router,
    permission_queue_router,
    gate_router,
    gate_guests_router,
    office_router,
    office_blocks_router,
    office_rooms_router,
    office_destinations_router,
    office_residents_router,
    office_identity_router,
    office_staff_router,
    office_password_router,
    office_audit_router,
    office_sms_router,
    office_export_router,
    internal_router,
)


class Health(BaseModel):
    status: str
    e2e_scratch: bool | None = None


class Ready(BaseModel):
    status: str
    user_version: int


def load_spec() -> dict:
    spec = yaml.safe_load(SPEC_PATH.read_text(encoding="utf-8"))
    if not isinstance(spec, dict) or not isinstance(spec.get("paths"), dict):
        raise RuntimeError(f"{SPEC_PATH} has no paths object")
    return spec


def ensure_routes_documented(app: FastAPI, spec: dict) -> None:
    documented = set(spec["paths"])
    routes = [*app.routes, *(route for router in ROUTERS for route in router.routes)]
    missing = sorted(
        {
            route.path
            for route in routes
            if getattr(route, "methods", None)
            and route.path not in DOCUMENTATION_PATHS
            and route.path not in documented
        }
    )
    if missing:
        joined = ", ".join(missing)
        raise RuntimeError(
            f"These routes are not in openapi.yaml: {joined}. "
            "Update the contract in the same change."
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Settings and Sentry start here so `import app.main` needs no secrets.
    # get_settings() still refuses to start without a valid APP_SECRET_KEY.
    get_settings()
    init_observability()
    ensure_routes_documented(app, load_spec())
    migrate()
    yield


def create_app() -> FastAPI:
    application = FastAPI(lifespan=lifespan, docs_url="/docs", redoc_url="/redoc")
    for router in ROUTERS:
        application.include_router(router)
    application.add_exception_handler(ApiError, api_error_handler)
    application.add_exception_handler(RequestValidationError, validation_error_handler)
    application.add_exception_handler(HTTPException, http_exception_handler)
    application.add_exception_handler(Exception, unhandled_exception_handler)
    return application


app = create_app()


@app.get("/health", response_model=Health, response_model_exclude_none=True)
def health() -> Health:
    if get_settings().e2e_scratch:
        return Health(status="ok", e2e_scratch=True)
    return Health(status="ok")


def _schema_version(connection: sqlite3.Connection) -> int:
    expected = {path.name for path in MIGRATIONS}
    if applied_migrations(connection) != expected:
        raise RuntimeError("The hall schema is not current.")
    return SCHEMA_VERSION


@app.get("/ready", response_model=Ready)
def ready() -> Ready:
    settings = get_settings()
    if is_hosted():
        try:
            from app.shared.db import create_connection

            connection = create_connection()
            try:
                user_version = _schema_version(connection)
            finally:
                connection.close()
        except (RuntimeError, OSError, TimeoutError, sqlite3.Error, turso_serverless.Error) as exc:
            raise ApiError(503, "not_ready", "The hall database could not be opened.") from exc
        return Ready(status="ready", user_version=user_version)
    path = settings.database_path
    if not path.is_file():
        raise ApiError(503, "not_ready", "The hall database could not be opened.")
    try:
        connection = sqlite3.connect(
            path.resolve().as_uri() + "?mode=ro",
            uri=True,
            timeout=settings.sqlite_busy_timeout_ms / 1000,
        )
        try:
            user_version = _schema_version(connection)
        finally:
            connection.close()
    except (sqlite3.Error, TimeoutError) as exc:
        raise ApiError(503, "not_ready", "The hall database could not be opened.") from exc
    return Ready(status="ready", user_version=user_version)


def custom_openapi() -> dict:
    settings = get_settings()
    if settings.environment != "development" and app.openapi_schema is not None:
        return app.openapi_schema
    spec = load_spec()
    ensure_routes_documented(app, spec)
    if settings.environment != "development":
        app.openapi_schema = spec
    return spec


app.openapi = custom_openapi


class CommitBeforeResponse:
    """Commit the request transaction before http.response.start."""

    def __init__(self, asgi_app: object) -> None:
        self.asgi_app = asgi_app

    async def __call__(self, scope: dict, receive: object, send: object) -> None:
        if scope["type"] != "http":
            await self.asgi_app(scope, receive, send)  # type: ignore[misc]
            return
        started = False
        failed = False

        async def send_after_commit(message: dict) -> None:
            nonlocal failed, started
            if failed:
                return
            if message["type"] == "http.response.start" and not started:
                try:
                    commit_request(scope)
                except Exception as exc:  # noqa: BLE001 - a failed commit is always a 500, whatever raised it
                    from app.shared.observability import report_exception

                    report_exception(exc)
                    failed = True
                    started = True
                    encoded = json.dumps(
                        error_content("internal_error", INTERNAL, request_id=current_request_id())
                    ).encode()
                    await send(  # type: ignore[misc]
                        {
                            "type": "http.response.start",
                            "status": 500,
                            "headers": [
                                (b"content-type", b"application/json"),
                                (b"content-length", str(len(encoded)).encode()),
                            ],
                        }
                    )
                    await send({"type": "http.response.body", "body": encoded})  # type: ignore[misc]
                    return
                started = True
            await send(message)  # type: ignore[misc]

        await self.asgi_app(scope, receive, send_after_commit)  # type: ignore[misc]


def _forwarded_peer_allowed(peer: str | None) -> bool:
    """True when this TCP peer may supply X-Forwarded-For.

    FORWARDED_ALLOW_IPS defaults to 127.0.0.1 (uvicorn's default). A comma
    list names proxy peers. "*" trusts every peer and is only safe when the
    platform proxy is the sole TCP client.
    """
    raw = os.environ.get("FORWARDED_ALLOW_IPS", "127.0.0.1").strip() or "127.0.0.1"
    if raw == "*":
        return True
    if peer is None:
        return False
    allowed = {part.strip() for part in raw.split(",") if part.strip()}
    return peer in allowed


def _request_header(scope: dict, name: bytes) -> str | None:
    """Every line of a header joined with commas, as RFC 9110 reads repeats.

    A proxy may add its own X-Forwarded-For line after one the caller sent, so
    the last hop must come from the joined value, never the first line.
    """
    values = [
        value.decode("latin-1").strip()
        for header_name, value in scope.get("headers", [])
        if header_name == name
    ]
    text = ", ".join(value for value in values if value)
    return text or None


class ForwardedClient:
    """Set the ASGI client used for per-address rate limits.

    On Fly (`FLY_APP_NAME` is set by the platform), use `Fly-Client-IP`. The
    edge sets and overwrites that header, so a caller cannot spoof it. Off Fly,
    when TRUST_FORWARDED_FOR=1, use the last X-Forwarded-For hop only if the
    TCP peer is listed in FORWARDED_ALLOW_IPS. Otherwise keep the raw TCP peer.
    """

    def __init__(self, asgi_app: object) -> None:
        self.asgi_app = asgi_app

    async def __call__(self, scope: dict, receive: object, send: object) -> None:
        if scope["type"] == "http":
            if os.environ.get("FLY_APP_NAME"):
                fly_ip = _request_header(scope, b"fly-client-ip")
                if fly_ip:
                    last_fly_ip = fly_ip.rsplit(",", 1)[-1].strip()
                    if last_fly_ip:
                        scope = {**scope, "client": (last_fly_ip, 0)}
            elif os.environ.get("TRUST_FORWARDED_FOR") == "1":
                peer = scope["client"][0] if scope.get("client") else None
                if _forwarded_peer_allowed(peer):
                    forwarded = _request_header(scope, b"x-forwarded-for")
                    if forwarded:
                        last = forwarded.rsplit(",", 1)[-1].strip()
                        if last:
                            scope = {**scope, "client": (last, 0)}
        await self.asgi_app(scope, receive, send)  # type: ignore[misc]


_DOC_PATHS = DOCUMENTATION_PATHS | {"/docs/", "/redoc/"}


class DocsGate:
    """Production hides the contract pages unless DOCS_ENABLED is set."""

    def __init__(self, asgi_app: object) -> None:
        self.asgi_app = asgi_app

    async def __call__(self, scope: dict, receive: object, send: object) -> None:
        if scope["type"] == "http" and scope.get("path") in _DOC_PATHS:
            if not get_settings().docs_enabled:
                encoded = json.dumps(
                    error_content("not_found", NOT_FOUND, request_id=current_request_id())
                ).encode()
                await send(  # type: ignore[misc]
                    {
                        "type": "http.response.start",
                        "status": 404,
                        "headers": [
                            (b"content-type", b"application/json"),
                            (b"content-length", str(len(encoded)).encode()),
                        ],
                    }
                )
                await send({"type": "http.response.body", "body": encoded})  # type: ignore[misc]
                return
        await self.asgi_app(scope, receive, send)  # type: ignore[misc]


# Inner middleware commits. Outer middleware sets the client and the request id.
app.add_middleware(CommitBeforeResponse)
app.add_middleware(ForwardedClient)
app.add_middleware(DocsGate)
app.add_middleware(RequestContext)
