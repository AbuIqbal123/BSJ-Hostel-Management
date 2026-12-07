"""Fail when OpenAPI routes drift from the Postman collection.

Run from the repository root or from backend/:

    python backend/scripts/check_docs.py
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
SPEC_PATH = ROOT / "backend" / "openapi.yaml"
POSTMAN = ROOT / "postman"


def fail(message: str) -> None:
    raise SystemExit(message)


def normalize_path(path: str) -> str:
    path = path.split("?", 1)[0].strip().strip("'\"")
    path = path.replace("{{baseUrl}}", "")
    path = re.sub(r"\{\{[^}]+\}\}", "{}", path)
    path = re.sub(r"\{[^}]+\}", "{}", path)
    if not path.startswith("/"):
        path = "/" + path
    path = re.sub(r"/{2,}", "/", path)
    if len(path) > 1:
        path = path.rstrip("/")
    return path


def postman_paths() -> set[str]:
    found: set[str] = set()
    for file in POSTMAN.rglob("*.request.yaml"):
        for line in file.read_text(encoding="utf-8").splitlines():
            if line.startswith("url:"):
                found.add(normalize_path(line.split(":", 1)[1]))
    return found


def openapi_paths() -> set[str]:
    spec = yaml.safe_load(SPEC_PATH.read_text(encoding="utf-8"))
    if not isinstance(spec, dict) or not isinstance(spec.get("paths"), dict):
        fail(f"{SPEC_PATH} has no paths object")
    return {normalize_path(path) for path in spec["paths"]}


def main() -> None:
    if not SPEC_PATH.is_file():
        fail(f"missing {SPEC_PATH}")
    paths = openapi_paths()
    missing_paths = sorted(paths - postman_paths())
    if missing_paths:
        fail("these openapi paths are not in the Postman collection: " + ", ".join(missing_paths))
    print(f"contract checks passed ({len(paths)} paths)")


if __name__ == "__main__":
    main()
