"""Importing the API module must not require secrets; starting still does."""

from __future__ import annotations

import importlib

import pytest


def test_import_app_main_without_secret_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_SECRET_KEY", "")
    monkeypatch.setenv("SENTRY_DSN", "")
    from app.shared.config import get_settings

    get_settings.cache_clear()
    # Reloading exercises module-level create_app without calling lifespan.
    import app.main as main

    importlib.reload(main)
    assert main.app is not None
    with pytest.raises(RuntimeError, match="APP_SECRET_KEY"):
        get_settings()
    get_settings.cache_clear()
