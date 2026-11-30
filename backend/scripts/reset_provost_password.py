"""Reset the provost password on the host.

Run from `backend/` on the machine that opens the hall database
(Fly SSH console or Render shell):

    .venv/bin/python scripts/reset_provost_password.py

The new password is typed at a hidden prompt and repeated. It is never an
argument, and this script never prints it. The existing password rules apply.
Sessions and access tokens are revoked. An audit row is written.

A CLI on the host was chosen over email reset because the hall has no
transactional email.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.shared import clock  # noqa: E402
from app.shared.audit import record_audit  # noqa: E402
from app.shared.auth.accounts import set_password  # noqa: E402
from app.shared.auth.password_rules import (  # noqa: E402
    PASSWORD_CLASS_PATTERN,
    PASSWORD_CLASSES_MESSAGE,
)
from app.shared.db import create_connection  # noqa: E402
from app.shared.migrate import migrate  # noqa: E402

import re  # noqa: E402


def password_is_strong(value: str) -> bool:
    if not 10 <= len(value) <= 200:
        return False
    return re.fullmatch(PASSWORD_CLASS_PATTERN, value) is not None


def reject_password_flag(argv: list[str]) -> None:
    for arg in argv:
        if arg == "-p" or arg == "--password" or arg.startswith("--password="):
            raise SystemExit("Type the password at the prompt. Do not pass it as an argument.")


def reset_provost_password(password: str) -> str:
    """Set the provost password. Return the provost user id."""
    if not password_is_strong(password):
        raise ValueError(PASSWORD_CLASSES_MESSAGE)
    migrate()
    now_text = clock.format_instant(clock.utc_now())
    connection = create_connection()
    try:
        row = connection.execute(
            """
            SELECT id, full_name, username
            FROM users
            WHERE role = 'provost' AND status = 'active'
            ORDER BY created_at
            LIMIT 1
            """
        ).fetchone()
        if row is None:
            raise RuntimeError("No active provost account exists.")
        user_id, full_name, username = row[0], row[1], row[2]
        set_password(connection, user_id, password, now_text)
        record_audit(
            connection,
            now_text,
            user_id,
            "user.password_reset",
            "person",
            user_id,
            f"{full_name} reset the provost password from the host CLI.",
            json.dumps(
                {
                    "actor_user_id": user_id,
                    "target_user_id": user_id,
                    "target_username": username,
                    "target_role": "provost",
                    "via": "host_cli",
                },
                sort_keys=True,
            ),
        )
        connection.commit()
        return user_id
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    reject_password_flag(args)
    if args:
        print("This command takes no arguments. Type the password at the prompt.", file=sys.stderr)
        return 2
    import getpass

    password = getpass.getpass("New password: ")
    repeated = getpass.getpass("Repeat password: ")
    if password != repeated:
        print("The passwords do not match.", file=sys.stderr)
        return 2
    if not password_is_strong(password):
        print(PASSWORD_CLASSES_MESSAGE, file=sys.stderr)
        return 2
    try:
        reset_provost_password(password)
    except (ValueError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print("Provost password updated. Existing sessions were revoked.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
