"""Internal late-notices cron and guest evidence retention."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.residents.guests.evidence_retention import purge_guest_evidence_blobs
from app.shared.auth.security import hash_password
from app.shared.migrate import migrate
from app.shared.testing_env import fixture_password


def test_internal_late_notices_requires_token(
    database_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.main import app
    from app.shared.config import get_settings

    monkeypatch.setenv("INTERNAL_CRON_TOKEN", "cron-test-token-32chars-minimum!!")
    get_settings.cache_clear()
    with TestClient(app) as client:
        assert client.post("/api/v1/internal/late-notices").status_code == 401
        ok = client.post(
            "/api/v1/internal/late-notices",
            headers={"Authorization": "Bearer cron-test-token-32chars-minimum!!"},
        )
        assert ok.status_code == 200
        body = ok.json()
        assert body["late_notices"] == "ok"
        assert set(body["purged"]) == {"stays", "identity_blobs", "payment_blobs"}
        again = client.post(
            "/api/v1/internal/late-notices",
            headers={"X-Internal-Cron-Token": "cron-test-token-32chars-minimum!!"},
        )
        assert again.status_code == 200
    get_settings.cache_clear()


def test_purge_deletes_blobs_after_retention_keeps_metadata(database_path: Path) -> None:
    migrate()
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA foreign_keys=ON;")
        host_id = "b22de000-0000-4000-8000-000000000002"
        stay_id = "aa220000-0000-4000-8000-0000000000a1"
        room_id = connection.execute(
            "SELECT id FROM rooms WHERE is_active = 1 LIMIT 1"
        ).fetchone()["id"]
        connection.execute(
            """
            INSERT INTO users (
              id, role, username, full_name, password_hash, status, created_at, updated_at
            ) VALUES (?, 'resident', '24-GLLB-118', 'Host', ?, 'active', ?, ?)
            """,
            (
                host_id,
                hash_password(fixture_password("host")),
                "2026-01-01T00:00:00Z",
                "2026-01-01T00:00:00Z",
            ),
        )
        connection.execute(
            """
            INSERT INTO residents (
              user_id, enrolment_number, course, room_id, guardian_name, guardian_phone,
              qr_token, presence, created_at, updated_at
            ) VALUES (?, '24-GLLB-118', NULL, ?, 'G', '+919876543210', 'bsj:v1:host', 'inside', ?, ?)
            """,
            (host_id, room_id, "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
        )
        connection.execute(
            """
            INSERT INTO guest_stays (
              id, host_resident_id, guest_name, relation, guest_start_date, guest_end_date, reason,
              status, payment_status, created_at, updated_at
            ) VALUES (
              ?, ?, 'Guest', 'sister', '2026-01-02', '2026-01-03', 'visit',
              'cancelled', 'unpaid', '2026-01-01T00:00:00Z', '2026-01-10T00:00:00Z'
            )
            """,
            (stay_id, host_id),
        )
        # Fixture grant already wrote identity metadata + blob; add payment evidence.
        connection.execute(
            """
            INSERT INTO guest_stay_payment_evidence (guest_stay_id, content, size_bytes)
            VALUES (?, ?, 4)
            """,
            (stay_id, b"\xff\xd8\xff\xd9"),
        )
        connection.commit()

        none = purge_guest_evidence_blobs(
            connection,
            now_text="2026-01-20T00:00:00Z",
            retention_days=90,
        )
        assert none["identity_blobs"] == 0
        assert connection.execute(
            "SELECT COUNT(*) FROM guest_stay_identity_documents WHERE guest_stay_id = ?",
            (stay_id,),
        ).fetchone()[0] == 1

        purged = purge_guest_evidence_blobs(
            connection,
            now_text="2026-04-20T00:00:00Z",
            retention_days=90,
        )
        assert purged["identity_blobs"] == 1
        assert purged["payment_blobs"] == 1
        meta = connection.execute(
            """
            SELECT guest_identity_kind, guest_identity_original_name, status
            FROM guest_stays WHERE id = ?
            """,
            (stay_id,),
        ).fetchone()
        assert meta["guest_identity_kind"] is not None
        assert meta["status"] == "cancelled"
        assert connection.execute(
            "SELECT COUNT(*) FROM guest_stay_identity_documents WHERE guest_stay_id = ?",
            (stay_id,),
        ).fetchone()[0] == 0
    finally:
        connection.close()


def test_purge_runs_the_same_statements_for_any_number_of_stays(
    database_path: Path, query_log
) -> None:
    """Every ended stay keeps matching the retention filter after its blobs go,
    so the cron must not pay one Turso round trip per stay. Three stays past
    the window are purged with one count and one delete per blob table."""
    migrate()
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA foreign_keys=ON;")
        host_id = "b22de000-0000-4000-8000-000000000002"
        room_id = connection.execute(
            "SELECT id FROM rooms WHERE is_active = 1 LIMIT 1"
        ).fetchone()["id"]
        connection.execute(
            """
            INSERT INTO users (
              id, role, username, full_name, password_hash, status, created_at, updated_at
            ) VALUES (?, 'resident', '24-GLLB-118', 'Host', ?, 'active', ?, ?)
            """,
            (
                host_id,
                hash_password(fixture_password("host")),
                "2026-01-01T00:00:00Z",
                "2026-01-01T00:00:00Z",
            ),
        )
        connection.execute(
            """
            INSERT INTO residents (
              user_id, enrolment_number, course, room_id, guardian_name, guardian_phone,
              qr_token, presence, created_at, updated_at
            ) VALUES (?, '24-GLLB-118', NULL, ?, 'G', '+919876543210', 'bsj:v1:host', 'inside', ?, ?)
            """,
            (host_id, room_id, "2026-01-01T00:00:00Z", "2026-01-01T00:00:00Z"),
        )
        stay_ids = [f"aa220000-0000-4000-8000-0000000000b{index}" for index in range(3)]
        for stay_id in stay_ids:
            connection.execute(
                """
                INSERT INTO guest_stays (
                  id, host_resident_id, guest_name, relation, guest_start_date, guest_end_date,
                  reason, status, payment_status, created_at, updated_at
                ) VALUES (
                  ?, ?, 'Guest', 'sister', '2026-01-02', '2026-01-03', 'visit',
                  'cancelled', 'unpaid', '2026-01-01T00:00:00Z', '2026-01-10T00:00:00Z'
                )
                """,
                (stay_id, host_id),
            )
            connection.execute(
                """
                INSERT INTO guest_stay_payment_evidence (guest_stay_id, content, size_bytes)
                VALUES (?, ?, 4)
                """,
                (stay_id, b"\xff\xd8\xff\xd9"),
            )
        connection.commit()

        query_log.reset()
        purged = purge_guest_evidence_blobs(
            connection,
            now_text="2026-04-20T00:00:00Z",
            retention_days=90,
        )

        assert purged == {"stays": 3, "identity_blobs": 3, "payment_blobs": 3}
        assert query_log.count == 3
        deletes = [sql for sql in query_log.statements if "delete" in sql.lower()]
        assert len(deletes) == 2
        assert connection.execute(
            "SELECT COUNT(*) FROM guest_stays WHERE host_resident_id = ?", (host_id,)
        ).fetchone()[0] == 3
    finally:
        connection.close()
