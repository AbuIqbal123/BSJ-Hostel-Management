"""Resident and guest identity metadata share one row reader."""

from __future__ import annotations

import sqlite3

import pytest

from app.residents.identity.documents import IdentityMetadata, metadata_from_row

COLUMNS = ("kind", "note", "original_name", "content_type", "uploaded_at", "uploaded_by")
COMPLETE = ("passport", "renewed", "id.pdf", "application/pdf", "2026-09-30T12:00:00Z", "u1")


def _row(prefix: str, values: tuple) -> sqlite3.Row:
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    select = ", ".join(f"? AS {prefix}{name}" for name in COLUMNS)
    return db.execute(f"SELECT {select}", values).fetchone()


@pytest.mark.parametrize("prefix", ["identity_document_", "guest_identity_"])
def test_complete_row_reads_under_either_prefix(prefix: str) -> None:
    assert metadata_from_row(_row(prefix, COMPLETE), prefix) == IdentityMetadata(
        kind="passport",
        note="renewed",
        original_name="id.pdf",
        content_type="application/pdf",
        uploaded_at="2026-09-30T12:00:00Z",
        uploaded_by="u1",
    )


@pytest.mark.parametrize(
    "index, value",
    [(0, "driving_licence"), (3, "image/gif"), (2, ""), (4, None), (5, None)],
)
def test_incomplete_row_reads_as_no_document(index: int, value: object) -> None:
    values = list(COMPLETE)
    values[index] = value
    assert metadata_from_row(_row("guest_identity_", tuple(values)), "guest_identity_") is None


def test_missing_row_and_empty_note() -> None:
    assert metadata_from_row(None, "identity_document_") is None
    values = list(COMPLETE)
    values[1] = None
    meta = metadata_from_row(_row("identity_document_", tuple(values)), "identity_document_")
    assert meta is not None and meta.note is None
