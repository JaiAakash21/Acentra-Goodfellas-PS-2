#!/usr/bin/env python
"""Create an administrator account.

Unlike the demo seed, this is safe to run in any environment: it asks for a
password interactively, enforces the password policy, and never writes a
default credential.

Usage:
    python scripts/create_admin.py --email you@example.com --name "Your Name"
"""

from __future__ import annotations

import argparse
import getpass
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND))

from sqlalchemy import select  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.logging import configure_logging  # noqa: E402
from app.db.session import session_scope, verify_mysql_connection  # noqa: E402
from app.models.enums import AuditAction, UserRole  # noqa: E402
from app.models.identity import User  # noqa: E402
from app.security.passwords import hash_password, validate_password_policy  # noqa: E402
from app.services import audit_service  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a CareBridge admin.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True)
    args = parser.parse_args()

    settings = get_settings()
    configure_logging(settings.log_level)
    settings.validate_runtime()

    info = verify_mysql_connection()
    print(f"MySQL {info['server_version']} — database '{info['database']}'")

    email = args.email.strip().lower()

    password = getpass.getpass("Password: ")
    confirm = getpass.getpass("Confirm password: ")
    if password != confirm:
        print("Passwords do not match.", file=sys.stderr)
        return 1

    issues = validate_password_policy(password)
    if issues:
        for issue in issues:
            print(f"  - {issue}", file=sys.stderr)
        return 1

    with session_scope() as db:
        existing = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
        if existing is not None:
            print(f"A user with email {email} already exists.", file=sys.stderr)
            return 1

        user = User(
            email=email,
            password_hash=hash_password(password),
            full_name=args.name.strip(),
            role=UserRole.ADMIN,
            is_active=True,
            is_demo_account=False,
            preferred_language="en",
        )
        db.add(user)
        db.flush()

        audit_service.record(
            db,
            action=AuditAction.USER_CREATED,
            summary=f"Administrator {email} created via create_admin.py.",
            actor_user_id=None,
            actor_label="create_admin script",
            object_type="user",
            object_id=user.id,
            meta={"role": UserRole.ADMIN.value},
        )

    print(f"Administrator created: {email}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
