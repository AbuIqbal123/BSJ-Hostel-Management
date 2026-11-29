"""Hall process observability.

The Sentry SDK stays behind this module. Routes and domain code never import it.
When SENTRY_DSN is empty, init is a no-op and reports are dropped.
"""

from __future__ import annotations

import logging
from typing import Any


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
