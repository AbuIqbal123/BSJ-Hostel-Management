"""Observability seam stays quiet without a DSN and skips probe traces."""

from __future__ import annotations

from app.shared.observability import _traces_sampler, report_exception


def test_report_exception_without_init_is_quiet() -> None:
    report_exception(RuntimeError("soft-launch verify must not require Sentry"))


def test_health_and_ready_are_not_traced() -> None:
    assert _traces_sampler({"asgi_scope": {"path": "/health"}}) == 0.0
    assert _traces_sampler({"asgi_scope": {"path": "/ready"}}) == 0.0
