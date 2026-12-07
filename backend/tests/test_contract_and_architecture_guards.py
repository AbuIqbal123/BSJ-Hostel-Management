"""Mechanical contract and architecture guards.

Replaces prose rules in AGENTS.md and skills with pytest checks:
- OpenAPI tag-to-URL-prefix alignment
- Ban on generic presentation fields (`title`, `subtitle`) in OpenAPI schemas
- Single-writer SQL guards for `residents.presence` and `status` transitions
- Continuous Native Generation (no checked-in mobile/ios or mobile/android)
"""

from __future__ import annotations

import re
import subprocess
import typing
from pathlib import Path

import yaml
from pydantic import BaseModel

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = REPO_ROOT / "backend"
SPEC_PATH = BACKEND_ROOT / "openapi.yaml"

PREFIX_TAGS: tuple[tuple[str, str], ...] = (
    ("/api/v1/auth", "Auth"),
    ("/api/v1/register", "Register"),
    ("/api/v1/gate", "Gate"),
    ("/api/v1/permissions", "Permissions"),
    ("/api/v1/me/permissions", "Permissions"),
    ("/api/v1/guest-stays", "Guest Stays"),
    ("/api/v1/me/guest-stays", "Guest Stays"),
    ("/api/v1/devices", "Devices"),
    ("/api/v1/admin", "Hall office"),
    ("/api/v1/destinations", "Resident"),
    ("/api/v1/me", "Resident"),
    ("/api/v1/internal", "Operations"),
    ("/health", "Operations"),
    ("/ready", "Operations"),
)


def _expected_tag(path: str) -> str:
    for prefix, tag in PREFIX_TAGS:
        if path == prefix or path.startswith(prefix + "/"):
            return tag
    raise AssertionError(f"Unmapped OpenAPI path prefix for {path!r}")


def test_openapi_tags_match_url_prefixes() -> None:
    spec = yaml.safe_load(SPEC_PATH.read_text(encoding="utf-8"))
    mismatches: list[str] = []
    for path, methods in sorted(spec["paths"].items()):
        expected = _expected_tag(path)
        for method, operation in methods.items():
            if not isinstance(operation, dict) or method.startswith("x-"):
                continue
            tags = operation.get("tags") or []
            if tags != [expected]:
                mismatches.append(f"{method.upper()} {path}: got {tags}, expected {[expected]}")
    assert mismatches == []


def _find_banned_schema_fields(node: object, path: str, found: list[str]) -> None:
    if isinstance(node, dict):
        props = node.get("properties")
        if isinstance(props, dict):
            for key, value in props.items():
                if key in {"title", "subtitle"}:
                    found.append(f"{path}.{key}")
                _find_banned_schema_fields(value, f"{path}.{key}", found)
        if "items" in node:
            _find_banned_schema_fields(node["items"], f"{path}[]", found)
        for combiner in ("allOf", "anyOf", "oneOf"):
            items = node.get(combiner)
            if isinstance(items, list):
                for idx, sub in enumerate(items):
                    _find_banned_schema_fields(sub, f"{path}.{combiner}[{idx}]", found)


def test_openapi_response_schemas_forbid_generic_presentation_fields() -> None:
    spec = yaml.safe_load(SPEC_PATH.read_text(encoding="utf-8"))
    found: list[str] = []
    for schema_name, schema in spec.get("components", {}).get("schemas", {}).items():
        _find_banned_schema_fields(schema, schema_name, found)
    assert found == []


def _non_test_backend_files() -> list[Path]:
    return sorted(
        path
        for path in (BACKEND_ROOT / "app").rglob("*.py")
        if "tests" not in path.parts
    )


def _set_clauses_for_table(sql_text: str, table: str) -> list[str]:
    pattern = re.compile(
        rf"\bUPDATE\s+{table}\s+SET\b(?P<set_clause>.*?)(?:\bWHERE\b|\bRETURNING\b|$)",
        re.IGNORECASE | re.DOTALL,
    )
    return [match.group("set_clause") for match in pattern.finditer(sql_text)]


def test_presence_updates_confined_to_presence_module() -> None:
    offenders: list[str] = []
    allowed = BACKEND_ROOT / "app" / "shared" / "presence.py"
    for path in _non_test_backend_files():
        if path == allowed:
            continue
        text = path.read_text(encoding="utf-8")
        for set_clause in _set_clauses_for_table(text, "residents"):
            if re.search(r"\bpresence\s*=", set_clause, re.IGNORECASE):
                offenders.append(path.relative_to(REPO_ROOT).as_posix())
    assert offenders == []


def test_status_updates_confined_to_status_moves_module() -> None:
    offenders: list[str] = []
    allowed = BACKEND_ROOT / "app" / "shared" / "status_moves.py"
    for path in _non_test_backend_files():
        if path == allowed:
            continue
        text = path.read_text(encoding="utf-8")
        for table in ("outings", "permissions", "guest_stays"):
            for set_clause in _set_clauses_for_table(text, table):
                if re.search(r"\bstatus\s*=", set_clause, re.IGNORECASE):
                    offenders.append(f"{path.relative_to(REPO_ROOT).as_posix()} ({table})")
    assert offenders == []


def test_no_generated_native_mobile_dirs_committed() -> None:
    tracked = subprocess.check_output(
        ["git", "-C", str(REPO_ROOT), "ls-files", "mobile/ios", "mobile/android"],
        text=True,
    ).strip()
    assert tracked == ""
    gitignore = (REPO_ROOT / "mobile" / ".gitignore").read_text(encoding="utf-8")
    assert "/ios" in gitignore
    assert "/android" in gitignore


def _collect_missing_extra_forbid(tp: object, seen: set[type], offenders: list[str]) -> None:
    if tp is None or (isinstance(tp, type) and tp in seen):
        return
    if isinstance(tp, type) and issubclass(tp, BaseModel):
        seen.add(tp)
        if tp.model_config.get("extra") != "forbid":
            offenders.append(f"{tp.__module__}.{tp.__name__}")
        for field in tp.model_fields.values():
            _collect_missing_extra_forbid(field.annotation, seen, offenders)
    for arg in typing.get_args(tp):
        _collect_missing_extra_forbid(arg, seen, offenders)


def test_route_models_forbid_extra() -> None:
    from app.main import ROUTERS

    seen: set[type] = set()
    offenders: list[str] = []
    for router in ROUTERS:
        for route in router.routes:
            _collect_missing_extra_forbid(getattr(route, "response_model", None), seen, offenders)
            dependant = getattr(route, "dependant", None)
            if dependant:
                for param in getattr(dependant, "body_params", None) or []:
                    _collect_missing_extra_forbid(param.field_info.annotation, seen, offenders)
    assert offenders == []
