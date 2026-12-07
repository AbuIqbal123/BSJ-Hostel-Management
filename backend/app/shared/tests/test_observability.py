"""Observability seam stays quiet without a DSN and skips probe traces."""

from __future__ import annotations

import pytest
import sentry_sdk

from app.shared.observability import (
    _traces_sampler,
    init_observability,
    report_exception,
    scrub_breadcrumb,
    scrub_event,
    scrub_transaction,
)


def test_report_exception_without_init_is_quiet() -> None:
    report_exception(RuntimeError("soft-launch verify must not require Sentry"))


def test_health_and_ready_are_not_traced() -> None:
    assert _traces_sampler({"asgi_scope": {"path": "/health"}}) == 0.0
    assert _traces_sampler({"asgi_scope": {"path": "/ready"}}) == 0.0


def test_init_observability_is_noop_under_pytest() -> None:
    """conftest clears SENTRY_DSN so pytest never opens the real project."""
    init_observability()
    assert not sentry_sdk.is_initialized()


def test_init_observability_wires_scrubbers_and_pii_flags(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.shared.config import get_settings

    captured: dict[str, object] = {}

    def fake_init(**kwargs: object) -> None:
        captured.update(kwargs)

    monkeypatch.setenv("SENTRY_DSN", "https://public@example.invalid/1")
    get_settings.cache_clear()
    monkeypatch.setattr(sentry_sdk, "init", fake_init)
    try:
        init_observability()
    finally:
        monkeypatch.delenv("SENTRY_DSN", raising=False)
        get_settings.cache_clear()

    assert captured["send_default_pii"] is False
    assert captured["include_local_variables"] is False
    assert captured["max_request_body_size"] == "never"
    assert captured["before_send"] is scrub_event
    assert captured["before_send_transaction"] is scrub_transaction
    assert captured["before_breadcrumb"] is scrub_breadcrumb
