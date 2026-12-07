"""Hall process observability.

The Sentry SDK stays behind this module. Routes and domain code never import it.
When SENTRY_DSN is empty, init is a no-op and reports are dropped.
"""

from __future__ import annotations

import logging
import re
from typing import Any
from urllib.parse import unquote, urlparse

# key=value or key: value shapes that must never leave the process.
# A plain secret pair redacts the single token after the separator. An
# Authorization value may carry a scheme word first ("Bearer", "Basic",
# "token"), so its redacted span covers the scheme word and the token.
_SECRET_PAIR = re.compile(
    r"(?i)\b(password|passwd|secret|token|refresh_token|access_token|qr_payload|qr_token|api[_-]?key|app_secret_key)\b\s*([=:])\s*\S+"
)
_AUTH_PAIR = re.compile(
    r"(?i)\b(authorization)\b\s*([=:])\s*(?:[A-Za-z]+\s+)?\S+"
)
_COOKIE_PAIR = re.compile(
    r"(?i)\b((?:set-)?cookie)\b\s*([=:])\s*[^;\s]+(?:\s*;\s*[^;\s=]+(?:=[^;\s]*)?)*"
)
_HALL_PASS = re.compile(r"(?i)\bbsj:v\d+:\S+")
_JWT = re.compile(
    r"\beyJ[A-Za-z0-9_-]{4,}\.[A-Za-z0-9_-]{4,}(?:\.[A-Za-z0-9_-]*)?\b"
)
_BEARER = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{4,}")
_EMAIL = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
_ENROLMENT = re.compile(r"(?i)\b(?:\d{2}-[A-Z]{2,8}-\d{2,6}|G[A-Z]\d{4})\b")
_PHONE = re.compile(r"(?<![0-9A-Za-z-])(?:\+?\d[\d\s().-]{8,18}\d)(?![0-9A-Za-z-])")
_ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

_UUID_SEGMENT = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)
_HEX_ID_SEGMENT = re.compile(r"^[0-9a-fA-F]{16,}$")
_NUMERIC_SEGMENT = re.compile(r"^\d+$")
_FULL_URL = re.compile(r"https?://[^\s\"'<>]+")
_PATH_TOKEN = re.compile(r"(?:^|(?<=[\s\"'(\[=]))(/[^\s\"'<>]+)")
_SQL_STRING_LITERAL = re.compile(r"'(?:''|[^'])*'")
_SQL_START = re.compile(r"^\s*(?:SELECT|INSERT|UPDATE|DELETE|WITH|PRAGMA)\b", re.IGNORECASE)

_URL_KEYS = frozenset(
    {"http.url", "url", "url.full", "http.target", "url.path", "url.route", "http.route"}
)
_SQL_KEYS = frozenset({"db.statement", "db.query.text"})
_DROP_SPAN_KEYS = frozenset(
    {
        "http.query",
        "url.query",
        "http.fragment",
        "url.fragment",
        "query",
        "query_string",
        "params",
        "route.params",
        "body",
        "http.request.body",
        "http.response.body",
        "request.body",
        "response.body",
        "data",
        "db.params",
        "db.statement.params",
        "cookies",
        "cookie",
        "set-cookie",
        "authorization",
        "headers",
        "http.headers",
        "http.request.headers",
        "http.response.headers",
    }
)
_DROP_KEY_SUBSTRINGS = (
    "header",
    "cookie",
    "body",
    "token",
    "secret",
    "password",
    "authorization",
    "param",
)


def _redact_phone(match: re.Match[str]) -> str:
    raw = match.group(0)
    if _ISO_DATE.fullmatch(raw):
        return raw
    digits = sum(ch.isdigit() for ch in raw)
    if 10 <= digits <= 15:
        return "[redacted]"
    return raw


def scrub_message(message: str) -> str:
    """Redact secrets, auth/cookie headers, tokens, emails, phones, and enrolments."""

    def _replace_pair(match: re.Match[str]) -> str:
        key, sep = match.group(1), match.group(2)
        gap = " " if sep == ":" else ""
        return f"{key}{sep}{gap}[redacted]"

    cleaned = _AUTH_PAIR.sub(_replace_pair, message)
    cleaned = _COOKIE_PAIR.sub(_replace_pair, cleaned)
    cleaned = _SECRET_PAIR.sub(_replace_pair, cleaned)
    cleaned = _HALL_PASS.sub("[redacted]", cleaned)
    cleaned = _JWT.sub("[redacted]", cleaned)
    cleaned = _BEARER.sub("Bearer [redacted]", cleaned)
    cleaned = _EMAIL.sub("[redacted]", cleaned)
    cleaned = _ENROLMENT.sub("[redacted]", cleaned)
    cleaned = _PHONE.sub(_redact_phone, cleaned)
    return cleaned


def _is_sensitive_segment(segment: str) -> bool:
    decoded = unquote(segment)
    if (
        _NUMERIC_SEGMENT.fullmatch(decoded)
        or _UUID_SEGMENT.fullmatch(decoded)
        or _HEX_ID_SEGMENT.fullmatch(decoded)
        or _ENROLMENT.fullmatch(decoded)
        or _EMAIL.fullmatch(decoded)
        or _HALL_PASS.fullmatch(decoded)
        or _JWT.fullmatch(decoded)
    ):
        return True
    digits = sum(ch.isdigit() for ch in decoded)
    if 10 <= digits <= 15 and _PHONE.fullmatch(decoded):
        return True
    return False


def _scrub_url_path(raw: str) -> str:
    """Strip scheme/host/query/fragment from a URL or path and mask ID segments."""
    stripped = raw.strip()
    if stripped.startswith(("http://", "https://")):
        path = urlparse(stripped).path or "/"
    else:
        path = stripped.split("?", 1)[0].split("#", 1)[0]
    if not path:
        return "/"
    trailing_slash = path.endswith("/") and len(path) > 1
    parts = [part for part in path.split("/") if part]
    masked = ["{id}" if _is_sensitive_segment(part) else part for part in parts]
    result = "/" + "/".join(masked)
    if trailing_slash and not result.endswith("/"):
        result += "/"
    return result


def _scrub_text_with_urls(text: str) -> str:
    cleaned = _FULL_URL.sub(lambda m: _scrub_url_path(m.group(0)), text)
    cleaned = _PATH_TOKEN.sub(lambda m: _scrub_url_path(m.group(0)), cleaned)
    return scrub_message(cleaned)


def _scrub_sql(statement: str) -> str:
    return scrub_message(_SQL_STRING_LITERAL.sub("?", statement))


def _should_drop_key(key: str) -> bool:
    lowered = key.strip().lower()
    if lowered in _DROP_SPAN_KEYS:
        return True
    return any(sub in lowered for sub in _DROP_KEY_SUBSTRINGS)


def _scrub_nested_value(value: Any) -> Any:
    if isinstance(value, str):
        return _scrub_text_with_urls(value)
    if isinstance(value, list):
        return [_scrub_nested_value(item) for item in value]
    if isinstance(value, dict):
        return _scrub_span_data(value)
    return value


def _scrub_span_data(data: dict[str, Any]) -> dict[str, Any]:
    cleaned: dict[str, Any] = {}
    for key, value in data.items():
        if not isinstance(key, str):
            continue
        if _should_drop_key(key):
            continue
        lowered = key.strip().lower()
        if lowered in _URL_KEYS and isinstance(value, str):
            cleaned[key] = _scrub_url_path(value)
        elif lowered in _SQL_KEYS and isinstance(value, str):
            cleaned[key] = _scrub_sql(value)
        else:
            cleaned[key] = _scrub_nested_value(value)
    return cleaned


def _scrub_span(span: Any) -> Any:
    if not isinstance(span, dict):
        return span
    cleaned = dict(span)
    op = str(cleaned.get("op") or "").lower()
    desc = cleaned.get("description")
    if isinstance(desc, str):
        if op.startswith("db") or _SQL_START.match(desc):
            cleaned["description"] = _scrub_sql(desc)
        else:
            cleaned["description"] = _scrub_text_with_urls(desc)
    data = cleaned.get("data")
    if isinstance(data, dict):
        cleaned["data"] = _scrub_span_data(data)
    return cleaned


def _scrub_common_text_fields(cleaned: dict[str, Any]) -> None:
    if isinstance(cleaned.get("message"), str):
        cleaned["message"] = _scrub_text_with_urls(cleaned["message"])
    logentry = cleaned.get("logentry")
    if isinstance(logentry, dict) and isinstance(logentry.get("message"), str):
        cleaned["logentry"] = {
            **logentry,
            "message": _scrub_text_with_urls(logentry["message"]),
        }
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
                    next_item["value"] = _scrub_text_with_urls(next_item["value"])
                scrubbed_values.append(next_item)
            cleaned["exception"] = {**exception, "values": scrubbed_values}


def _scrub_contexts(contexts: Any) -> Any:
    if not isinstance(contexts, dict):
        return contexts
    cleaned = dict(contexts)
    cleaned.pop("request", None)
    trace = cleaned.get("trace")
    if isinstance(trace, dict):
        cleaned["trace"] = _scrub_span(trace)
    return cleaned


def scrub_event(event: dict[str, Any], _hint: dict[str, Any]) -> dict[str, Any] | None:
    """Drop request bodies, cookies, auth headers, query strings, and user fields."""
    cleaned = dict(event)
    if "user" in cleaned:
        cleaned["user"] = {}
    cleaned.pop("request", None)
    if "contexts" in cleaned:
        cleaned["contexts"] = _scrub_contexts(cleaned["contexts"])
    _scrub_common_text_fields(cleaned)
    return cleaned


def scrub_breadcrumb(crumb: dict[str, Any], _hint: dict[str, Any]) -> dict[str, Any] | None:
    """Strip breadcrumb request/route PII and redact secrets in messages."""
    cleaned = dict(crumb)
    if isinstance(cleaned.get("message"), str):
        cleaned["message"] = _scrub_text_with_urls(cleaned["message"])
    data = cleaned.get("data")
    if isinstance(data, dict):
        category = str(cleaned.get("category") or cleaned.get("type") or "").lower()
        if category in {"http", "fetch", "xhr"}:
            safe_http: dict[str, Any] = {}
            if isinstance(data.get("method"), str):
                safe_http["method"] = data["method"]
            if isinstance(data.get("status_code"), int):
                safe_http["status_code"] = data["status_code"]
            if isinstance(data.get("url"), str):
                safe_http["url"] = _scrub_url_path(data["url"])
            cleaned["data"] = safe_http
        elif category == "navigation":
            safe_nav: dict[str, Any] = {}
            for key in ("from", "to"):
                if isinstance(data.get(key), str):
                    safe_nav[key] = _scrub_url_path(data[key])
            cleaned["data"] = safe_nav
        else:
            cleaned["data"] = {}
    return cleaned


def scrub_transaction(event: dict[str, Any], _hint: dict[str, Any]) -> dict[str, Any] | None:
    """Scrub transaction names, spans, contexts, and drop request/user/extra payloads."""
    cleaned = dict(event)
    cleaned.pop("request", None)
    cleaned.pop("user", None)
    cleaned.pop("extra", None)
    if "contexts" in cleaned:
        cleaned["contexts"] = _scrub_contexts(cleaned["contexts"])
    if isinstance(cleaned.get("transaction"), str):
        cleaned["transaction"] = _scrub_text_with_urls(cleaned["transaction"])
    spans = cleaned.get("spans")
    if isinstance(spans, list):
        cleaned["spans"] = [_scrub_span(span) for span in spans]
    breadcrumbs = cleaned.get("breadcrumbs")
    if isinstance(breadcrumbs, dict) and isinstance(breadcrumbs.get("values"), list):
        cleaned["breadcrumbs"] = {
            **breadcrumbs,
            "values": [
                scrub_breadcrumb(b, {}) if isinstance(b, dict) else b
                for b in breadcrumbs["values"]
            ],
        }
    elif isinstance(breadcrumbs, list):
        cleaned["breadcrumbs"] = [
            scrub_breadcrumb(b, {}) if isinstance(b, dict) else b
            for b in breadcrumbs
        ]
    _scrub_common_text_fields(cleaned)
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
        before_send_transaction=scrub_transaction,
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
