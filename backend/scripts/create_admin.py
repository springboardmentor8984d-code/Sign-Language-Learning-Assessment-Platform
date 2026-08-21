"""
create_admin.py
------------------
Sprint 4 / Phase 26: secure bootstrap for the platform's initial
administrator account.

No hardcoded email/password anywhere in this file or in application
source - credentials come from environment variables, or interactively
if not set (getpass, so the password is never echoed or captured in
shell history):

    ADMIN_EMAIL       - required (env) or prompted
    ADMIN_NAME        - optional (env) or prompted, defaults to "Administrator"
    ADMIN_PASSWORD    - required (env) or prompted via getpass (hidden input)

Usage:
    cd backend
    python scripts/create_admin.py
    # or non-interactively:
    ADMIN_EMAIL=admin@yourcompany.com ADMIN_PASSWORD='...' python scripts/create_admin.py

Idempotent by construction: if a user with ADMIN_EMAIL already exists,
this script never creates a second row. If that existing user is
already an administrator, it exits without changes. If it exists with
a different role, it prompts before promoting it (or use --force to
skip the prompt in a non-interactive pipeline) - it never silently
demotes/promotes anyone.
"""

import argparse
import getpass
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.security import hash_password  # noqa: E402
from app.database.models import User, UserRole  # noqa: E402
from app.database.session import session_scope  # noqa: E402
from app.repositories.user_repository import UserRepository  # noqa: E402

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _prompt_email() -> str:
    while True:
        email = input("Administrator email: ").strip().lower()
        if _EMAIL_PATTERN.match(email):
            return email
        print("That doesn't look like a valid email address. Try again.")


def _prompt_password() -> str:
    while True:
        password = getpass.getpass("Administrator password (min 8 chars, letters + numbers): ")
        confirm = getpass.getpass("Confirm password: ")
        if password != confirm:
            print("Passwords did not match. Try again.")
            continue
        if len(password) < 8 or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
            print("Password must be at least 8 characters and contain at least one letter and one number.")
            continue
        return password


def main() -> int:
    parser = argparse.ArgumentParser(description="Create or promote the platform's initial administrator account.")
    parser.add_argument("--force", action="store_true", help="Promote an existing non-administrator account without prompting.")
    args = parser.parse_args()

    email = os.environ.get("ADMIN_EMAIL", "").strip().lower() or _prompt_email()
    name = os.environ.get("ADMIN_NAME", "").strip() or "Administrator"
    password = os.environ.get("ADMIN_PASSWORD") or _prompt_password()

    if len(password) < 8 or not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        print("ERROR: ADMIN_PASSWORD must be at least 8 characters and contain at least one letter and one number.")
        return 1

    with session_scope() as db:
        repo = UserRepository(db)
        existing = repo.get_by_email(email)

        if existing is not None:
            if existing.role == UserRole.administrator:
                print(f"'{email}' is already an administrator. No changes made.")
                return 0

            if not args.force:
                answer = input(
                    f"'{email}' already exists with role '{existing.role.value}'. Promote to administrator? [y/N]: "
                ).strip().lower()
                if answer != "y":
                    print("Aborted. No changes made.")
                    return 1

            repo.update_role(existing, UserRole.administrator)
            db.commit()
            print(f"Promoted existing user '{email}' to administrator.")
            return 0

        user = User(email=email, name=name, password_hash=hash_password(password), role=UserRole.administrator)
        db.add(user)
        db.commit()
        print(f"Created administrator account for '{email}'.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
