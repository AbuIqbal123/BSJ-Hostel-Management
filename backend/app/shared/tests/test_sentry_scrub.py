"""Sentry events must not carry request PII or secret-shaped text."""

from __future__ import annotations

import json

from app.shared.observability import (
    scrub_breadcrumb,
    scrub_event,
    scrub_message,
    scrub_transaction,
)
from app.shared.testing_env import fixture_password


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


def test_scrub_message_redacts_pii_tokens_and_cookies() -> None:
    jwt = ".".join(["eyJ" + "hbGciOiJIUzI1NiJ9", "eyJ" + "zdWIiOiIxMjM0NSJ9", "signature123"])
    samples = [
        ("Email aisha.khan@amu.ac.in failed", ["aisha.khan@amu.ac.in"]),
        ("UK +44 7700 900123 and 07700 900123 and 02079460958", ["7700", "900123", "02079460958"]),
        ("Intl +91 98765 43210 and +1 (555) 234-5678", ["98765", "43210", "555", "234-5678"]),
        ("Enrolments 24-GLLB-118, 24-BA-002, GL1234", ["24-GLLB-118", "24-BA-002", "GL1234"]),
        (f"Bearer my-secret-token-99 and {jwt}", ["my-secret-token-99", jwt, "eyJhbGci"]),
        ("Cookie: session=abc123; csrftoken=xyz789", ["abc123", "xyz789"]),
        ("Set-Cookie: sid=deadbeef; HttpOnly", ["deadbeef"]),
    ]
    for raw, forbidden in samples:
        cleaned = scrub_message(raw)
        for secret in forbidden:
            assert secret not in cleaned, f"{secret!r} leaked in {cleaned!r}"
        assert "[redacted]" in cleaned

    # ISO calendar dates are not phone numbers or enrolment numbers
    assert scrub_message("Hall date 2026-09-18 ok") == "Hall date 2026-09-18 ok"


def test_scrub_event_drops_contexts_request_and_scrubs_pii() -> None:
    jwt = ".".join(["eyJ" + "hbGciOiJIUzI1NiJ9", "eyJ" + "1c2VyIjoiYWlzaGEifQ", "sig999"])
    event = {
        "message": f"User 24-GLLB-118 email aisha@example.com phone +44 7700 900123 {jwt}",
        "logentry": {"message": "GET /api/v1/register/residents/42?q=Aisha"},
        "exception": {
            "values": [{"type": "Error", "value": "Cookie: session=s1 Authorization: Bearer tok99"}]
        },
        "contexts": {
            "request": {"url": "https://hall.example/api?q=Aisha", "headers": {"Cookie": "s=1"}},
            "runtime": {"name": "CPython"},
        },
    }
    cleaned = scrub_event(event, {})
    assert cleaned is not None
    assert "request" not in cleaned["contexts"]
    assert cleaned["contexts"]["runtime"] == {"name": "CPython"}
    for needle in ("24-GLLB-118", "aisha@example.com", "900123", jwt, "q=Aisha", "session=s1", "tok99"):
        assert needle not in cleaned["message"]
        assert needle not in cleaned["logentry"]["message"]
        assert needle not in cleaned["exception"]["values"][0]["value"]
    assert cleaned["logentry"]["message"] == "GET /api/v1/register/residents/{id}"


def test_scrub_transaction_scrubs_names_spans_urls_and_drops_sensitive_fields() -> None:
    jwt = ".".join(["eyJ" + "hbGciOiJIUzI1NiJ9", "eyJ" + "yb2xlIjoicmVzaWRlbnQifQ", "sigabc"])
    tx = {
        "type": "transaction",
        "transaction": "GET /api/v1/register/residents/24-GLLB-118?q=Aisha+Khan&phone=%2B919876543210",
        "request": {"url": "https://hall.example/api/v1/me?q=Aisha", "headers": {"Authorization": "Bearer secret"}},
        "user": {"id": "u1", "email": "aisha@example.com"},
        "extra": {"raw_body": "secret"},
        "contexts": {
            "request": {"cookies": "session=abc"},
            "trace": {
                "op": "http.server",
                "description": f"GET https://hall.example/api/v1/residents/99?q=Aisha Authorization: Bearer tok123 {jwt}",
                "data": {
                    "http.url": "https://hall.example/api/v1/register/residents/123?q=Aisha",
                    "http.query": "q=Aisha",
                    "url.query": "phone=+447700900123",
                    "http.request.header.authorization": f"Bearer {jwt}",
                    "http.request.headers": {"Cookie": "sid=1"},
                    "http.method": "GET",
                },
            },
        },
        "spans": [
            {
                "op": "http.client",
                "description": "GET https://api.example/users/24-BA-002/profile?q=Maryam&email=maryam@example.com",
                "data": {
                    "http.url": "https://api.example/users/550e8400-e29b-41d4-a716-446655440000?q=Maryam",
                    "http.query": "q=Maryam",
                    "url.query": "email=maryam@example.com",
                    "headers": {"Authorization": "Bearer topsecret", "Cookie": "c=1"},
                    "body": json.dumps({"password": fixture_password("scrub")}),
                    "http.status_code": 200,
                },
            },
            {
                "op": "db.sql.query",
                "description": "SELECT * FROM users WHERE email = 'aisha@example.com' AND phone = '+44 7700 900123'",
                "data": {
                    "db.statement": "SELECT * FROM residents WHERE enrolment_number = '24-GLLB-118'",
                    "db.params": ["24-GLLB-118"],
                    "db.system": "sqlite",
                },
            },
            {
                "op": "function",
                "description": "notify +91 98765 43210 aisha@example.com 24-GLLB-118 Bearer tok88",
                "data": {
                    "detail": "Cookie: session=abc123",
                    "count": 3,
                },
            },
        ],
        "breadcrumbs": [
            {
                "category": "http",
                "message": "GET /api/v1/me?q=Aisha",
                "data": {
                    "method": "GET",
                    "status_code": 200,
                    "url": "https://hall.example/api/v1/residents/42?q=Aisha",
                    "headers": {"Authorization": "Bearer secret"},
                },
            },
            {
                "category": "navigation",
                "data": {
                    "from": "/staff/office/resident/24-GLLB-118?tab=late",
                    "to": "/(resident)/profile?email=aisha@example.com",
                    "params": {"phone": "+44 7700 900123"},
                },
            },
        ],
    }

    cleaned = scrub_transaction(tx, {})
    assert cleaned is not None
    assert "request" not in cleaned
    assert "user" not in cleaned
    assert "extra" not in cleaned
    assert "request" not in cleaned["contexts"]
    assert cleaned["transaction"] == "GET /api/v1/register/residents/{id}"

    trace = cleaned["contexts"]["trace"]
    assert "q=Aisha" not in trace["description"]
    assert "tok123" not in trace["description"]
    assert jwt not in trace["description"]
    assert trace["description"].startswith("GET /api/v1/residents/{id}")
    assert trace["data"] == {"http.url": "/api/v1/register/residents/{id}", "http.method": "GET"}

    http_span, db_span, fn_span = cleaned["spans"]
    assert http_span["description"] == "GET /users/{id}/profile"
    assert http_span["data"] == {"http.url": "/users/{id}", "http.status_code": 200}

    assert "aisha@example.com" not in db_span["description"]
    assert "900123" not in db_span["description"]
    assert db_span["description"] == "SELECT * FROM users WHERE email = ? AND phone = ?"
    assert db_span["data"] == {
        "db.statement": "SELECT * FROM residents WHERE enrolment_number = ?",
        "db.system": "sqlite",
    }

    assert "98765" not in fn_span["description"]
    assert "aisha@example.com" not in fn_span["description"]
    assert "24-GLLB-118" not in fn_span["description"]
    assert "tok88" not in fn_span["description"]
    assert "abc123" not in fn_span["data"]["detail"]
    assert fn_span["data"]["count"] == 3

    http_crumb, nav_crumb = cleaned["breadcrumbs"]
    assert http_crumb["message"] == "GET /api/v1/me"
    assert http_crumb["data"] == {
        "method": "GET",
        "status_code": 200,
        "url": "/api/v1/residents/{id}",
    }
    assert nav_crumb["data"] == {
        "from": "/staff/office/resident/{id}",
        "to": "/(resident)/profile",
    }

