"""Hall process observability.

The Sentry SDK stays behind this module. Routes and domain code never import it.
When SENTRY_DSN is empty, init is a no-op and reports are dropped.
"""

from __future__ import annotations

import logging
import re
from typing import Any

# key=value or key: value shapes that must never leave the process.
# A plain secret pair redacts the single token after the separator. An
# Authorization value may carry a scheme word first ("Bearer", "Basic",
# "token"), so its redacted span covers the scheme word and the token.
_SECRET_PAIR = re.compile(
    r"(?i)\b(password|passwd|secret|token|api[_-]?key|app_secret_key)\b\s*([=:])\s*\S+"
)
_AUTH_PAIR = re.compile(
    r"(?i)\b(authorization)\b\s*([=:])\s*(?:[A-Za-z]+\s+)?\S+"
)


def scrub_message(message: str) -> str:
    """Redact secret-shaped key=value pairs in a free-text message."""

    def _replace(match: re.Match[str]) -> str:
        key, sep = match.group(1), match.group(2)
        gap = " " if sep == ":" else ""
        return f"{key}{sep}{gap}[redacted]"

    return _AUTH_PAIR.sub(_replace, _SECRET_PAIR.sub(_replace, message))


def scrub_event(event: dict[str, Any], _hint: dict[str, Any]) -> dict[str, Any] | None:
    """Drop request bodies, cookies, auth headers, query strings, and user fields."""
    cleaned = dict(event)
    if "user" in cleaned:
        cleaned["user"] = {}
    cleaned.pop("request", None)
    if isinstance(cleaned.get("message"), str):
        cleaned["message"] = scrub_message(cleaned["message"])
    logentry = cleaned.get("logentry")
    if isinstance(logentry, dict) and isinstance(logentry.get("message"), str):
        cleaned["logentry"] = {**logentry, "message": scrub_message(logentry["message"])}
    exception = cleaned.get("exception")
    if isinstance(exception, dict):
        values = exception.get("values")
        if isinstance(values, list):
            scrubbed_values = []
            for item in values:
                if not isinstance(item, dict):
                    scrubbed_values.append(item)
                    continue
                next_item = dict(item)
                if isinstance(next_item.get("value"), str):
                    next_item["value"] = scrub_message(next_item["value"])
                scrubbed_values.append(next_item)
            cleaned["exception"] = {**exception, "values": scrubbed_values}
    return cleaned


def scrub_breadcrumb(crumb: dict[str, Any], _hint: dict[str, Any]) -> dict[str, Any] | None:
    """Strip breadcrumb request-shaped data and redact secret pairs in messages."""
    cleaned = dict(crumb)
    if isinstance(cleaned.get("message"), str):
        cleaned["message"] = scrub_message(cleaned["message"])
    data = cleaned.get("data")
    if isinstance(data, dict):
        cleaned["data"] = {}
    return cleaned


def init_observability() -> None:
    """Start error and trace reporting when a DSN is configured."""
    from app.shared.config import get_settings

    settings = get_settings()
    dsn = settings.sentry_dsn.strip()
    if not dsn:
        return

    import sentry_sdk
    from sentry_sdk.integrations.logging import LoggingIntegration

    release = settings.sentry_release.strip() or None
    sentry_sdk.init(
        dsn=dsn,
        environment=settings.environment,
        release=release,
        traces_sample_rate=settings.sentry_traces_sample_rate,
        send_default_pii=False,
        include_local_variables=False,
        max_request_body_size="never",
        before_send=scrub_event,
        before_breadcrumb=scrub_breadcrumb,
        # Soft-launch noise: skip shallow probes that do not name hall behaviour.
        traces_sampler=_traces_sampler,
        # Keep ERROR logs as breadcrumbs only. Exceptions go through report_exception.
        integrations=[
            LoggingIntegration(level=logging.INFO, event_level=None),
        ],
    )


def report_exception(exc: BaseException) -> None:
    """Send an exception the hall already handled as a 500."""
    import sentry_sdk

    if not sentry_sdk.is_initialized():
        return
    sentry_sdk.capture_exception(exc)


def _traces_sampler(sampling_context: dict[str, Any]) -> float:
    parent = sampling_context.get("parent_sampled")
    if parent is not None:
        return float(parent)

    from app.shared.config import get_settings

    path = ""
    asgi = sampling_context.get("asgi_scope") or {}
    if isinstance(asgi, dict):
        path = str(asgi.get("path") or "")
    if path in {"/health", "/ready"}:
        return 0.0
    return get_settings().sentry_traces_sample_rate
