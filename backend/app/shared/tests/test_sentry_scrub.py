"""Sentry events must not carry request PII or secret-shaped text."""

from __future__ import annotations

from app.shared.observability import scrub_breadcrumb, scrub_event, scrub_message


def test_scrub_message_redacts_auth_scheme_and_token() -> None:
    assert scrub_message("Authorization: Basic dXNlcjpwYXNz") == (
        "Authorization: [redacted]"
    )
    assert scrub_message("Authorization: token abc123") == (
        "Authorization: [redacted]"
    )
    assert scrub_message("Authorization: Bearer abc.def.ghi") == (
        "Authorization: [redacted]"
    )


def test_scrub_message_redacts_key_value_secrets() -> None:
    assert scrub_message("token=abc123 and password: hunter2") == (
        "token=[redacted] and password: [redacted]"
    )
    assert scrub_message("Authorization: Bearer abc.def.ghi") == (
        "Authorization: [redacted]"
    )
    assert "abc.def.ghi" not in scrub_message("authorization=Bearer abc.def.ghi")
    assert scrub_message("plain text") == "plain text"


def test_scrub_event_strips_request_user_and_auth() -> None:
    event = {
        "message": "Authorization=Bearer xyz APP_SECRET_KEY=sekrit",
        "user": {"id": "u1", "email": "a@b.c", "ip_address": "1.2.3.4"},
        "request": {
            "url": "https://example/api?token=abc",
            "cookies": {"session": "s"},
            "headers": {
                "Authorization": "Bearer xyz",
                "Cookie": "session=s",
                "Content-Type": "application/json",
            },
            "query_string": "token=abc&q=1",
            "data": {"password": "no"},
        },
        "extra": {"keep": True},
    }
    cleaned = scrub_event(event, {})
    assert cleaned is not None
    assert cleaned["user"] == {}
    assert "request" not in cleaned or cleaned.get("request") in ({}, None)
    assert "[redacted]" in cleaned["message"]
    assert "Bearer xyz" not in cleaned["message"]
    assert "sekrit" not in cleaned["message"]
    assert cleaned["extra"] == {"keep": True}


def test_scrub_breadcrumb_strips_request_data() -> None:
    crumb = {
        "message": "password=secret",
        "data": {"Authorization": "Bearer x", "url": "/x?token=1"},
    }
    cleaned = scrub_breadcrumb(crumb, {})
    assert cleaned is not None
    assert cleaned["message"] == "password=[redacted]"
    assert cleaned.get("data") in ({}, None) or "Authorization" not in (cleaned.get("data") or {})
