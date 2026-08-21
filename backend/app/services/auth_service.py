"""
auth_service.py
------------------
Sprint 4: registration, login, JWT access tokens, and the full refresh
token lifecycle (issue / rotate / revoke), all backed by PostgreSQL.

Sprint 1-3 history: storage moved from reports/users.json to PostgreSQL
via UserRepository in Sprint 3; password hashing/JWT logic lived
directly in this file using stdlib hashlib + PyJWT. Sprint 4 moves the
actual cryptographic primitives out to app/core/security.py (so they
can be unit tested and reused independently of this service) and adds
refresh tokens, password change, and structured security-event logging
on top.
"""

import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
    TokenError,
)
from app.database.models import User, UserRole
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.user_repository import UserRepository

logger = logging.getLogger(__name__)

# Structured security event logging (Phase 25). A single dedicated
# logger/prefix makes these events easy to grep or route to a separate
# sink later without touching every call site. NEVER log passwords, raw
# JWTs, raw refresh tokens, or the secret key - only user_id/email-free
# identifiers and outcome.
security_logger = logging.getLogger("security_events")


class AuthError(Exception):
    """Raised for any authentication failure meant to become a 401."""


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = UserRepository(db)
        self.refresh_repo = RefreshTokenRepository(db)

    # ---- registration ----

    def register(self, name: str, email: str, password: str, role: str = "learner") -> dict:
        """
        Phase 5: public self-registration always creates a learner in
        practice, because UserRegister (the Pydantic schema bound to the
        public endpoint) has no `role` field for a client to submit in
        the first place - see docs/authentication_audit.md §3. The
        `role` parameter here exists only for internal/admin-driven
        creation flows that explicitly choose to pass something else;
        it is never populated from untrusted request data.
        """
        if self.repo.email_exists(email):
            raise AuthError("An account with this email already exists.")

        user = self.repo.create(
            email=email, name=name, password_hash=hash_password(password), role=UserRole(role),
        )
        self.db.commit()
        security_logger.info("security_event=registration user_id=%s role=%s", user.id, user.role.value)
        return self._public(user)

    # ---- login ----

    def authenticate(self, email: str, password: str) -> dict:
        user = self.repo.get_by_email(email)
        if user is None:
            security_logger.warning("security_event=login_failed reason=no_such_user")
            raise AuthError("Incorrect email or password.")

        is_valid, upgraded_hash = verify_password(password, user.password_hash)
        if not is_valid:
            security_logger.warning("security_event=login_failed user_id=%s reason=bad_password", user.id)
            raise AuthError("Incorrect email or password.")

        if upgraded_hash is not None:
            # Phase 4: transparent upgrade from legacy PBKDF2 to Argon2id
            # on a successful login - never triggered on a failed attempt.
            self.repo.update_password_hash(user, upgraded_hash)

        if not user.is_active:
            security_logger.warning("security_event=login_rejected user_id=%s reason=inactive_account", user.id)
            raise AuthError("This account has been deactivated.")

        self.db.commit()
        security_logger.info("security_event=login_success user_id=%s", user.id)
        return self._public(user)

    def get_user_by_id(self, user_id: str) -> dict | None:
        user = self.repo.get_by_id(user_id)
        return self._public(user) if user else None

    def get_user_row_by_id(self, user_id: str) -> User | None:
        """Some callers (profile/admin routes) need the ORM row itself, not the public dict."""
        return self.repo.get_by_id(user_id)

    @staticmethod
    def _public(user: User) -> dict:
        """The shared dict shape returned to routes/JWT issuance - never includes password_hash."""
        return {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role.value if hasattr(user.role, "value") else user.role,
            "is_active": user.is_active,
            "created_at": user.created_at.isoformat() if user.created_at else None,
        }

    # ---- access tokens (Phase 7) ----

    def create_access_token(self, user: dict) -> str:
        token, _ = create_access_token(user_id=user["id"], role=user["role"])
        return token

    def decode_token(self, token: str) -> dict:
        try:
            return decode_access_token(token)
        except TokenError as e:
            raise AuthError(str(e))

    # ---- full token issuance (access + refresh), Phase 6/8 ----

    def issue_token_pair(self, user: dict, user_agent: str | None = None) -> dict:
        access_token, access_expires_at = create_access_token(user_id=user["id"], role=user["role"])
        raw_refresh = generate_refresh_token()
        expires_at = datetime.now(timezone.utc) + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )
        self.refresh_repo.create(
            user_id=user["id"], token_hash=hash_refresh_token(raw_refresh), expires_at=expires_at, user_agent=user_agent,
        )
        self.db.commit()
        return {
            "access_token": access_token,
            "refresh_token": raw_refresh,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        }

    # ---- refresh (Phase 8): validate, rotate, reissue ----

    def refresh(self, raw_refresh_token: str, user_agent: str | None = None) -> dict:
        token_hash = hash_refresh_token(raw_refresh_token)
        row = self.refresh_repo.get_by_hash(token_hash)

        if row is None:
            security_logger.warning("security_event=refresh_rejected reason=unknown_token")
            raise AuthError("Invalid refresh token.")

        if row.revoked_at is not None:
            # Phase 30: reuse of an already-rotated/revoked refresh token is
            # a strong signal of a stolen token - the whole session family
            # for this user is revoked defensively, not just this one row.
            security_logger.warning(
                "security_event=refresh_reuse_detected user_id=%s - revoking all sessions", row.user_id
            )
            self.refresh_repo.revoke_all_for_user(row.user_id)
            self.db.commit()
            raise AuthError("This refresh token has already been used or revoked. All sessions have been logged out for safety.")

        if not self.refresh_repo.is_valid(row):
            security_logger.warning("security_event=refresh_rejected user_id=%s reason=expired", row.user_id)
            raise AuthError("Refresh token has expired. Please log in again.")

        user = self.repo.get_by_id(row.user_id)
        if user is None or not user.is_active:
            security_logger.warning("security_event=refresh_rejected user_id=%s reason=inactive_or_missing_user", row.user_id)
            raise AuthError("This account is no longer active.")

        self.refresh_repo.mark_used(row)

        # Rotation: issue a brand-new refresh token and link the old row
        # to it, then revoke the old row. A future replay of the old raw
        # token now hits the `revoked_at is not None` branch above.
        public_user = self._public(user)
        access_token, _ = create_access_token(user_id=public_user["id"], role=public_user["role"])
        new_raw_refresh = generate_refresh_token()
        new_expires_at = datetime.now(timezone.utc) + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )
        new_row = self.refresh_repo.create(
            user_id=user.id, token_hash=hash_refresh_token(new_raw_refresh), expires_at=new_expires_at, user_agent=user_agent,
        )
        self.refresh_repo.rotate(row, new_row)
        self.db.commit()

        security_logger.info("security_event=refresh_success user_id=%s", user.id)
        return {
            "access_token": access_token,
            "refresh_token": new_raw_refresh,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        }

    # ---- logout (Phase 10) ----

    def logout(self, raw_refresh_token: str) -> None:
        row = self.refresh_repo.get_by_hash(hash_refresh_token(raw_refresh_token))
        if row is not None:
            self.refresh_repo.revoke(row)
            self.db.commit()
            security_logger.info("security_event=logout user_id=%s", row.user_id)

    def logout_all(self, user_id: str) -> int:
        count = self.refresh_repo.revoke_all_for_user(user_id)
        self.db.commit()
        security_logger.info("security_event=logout_all user_id=%s sessions_revoked=%s", user_id, count)
        return count

    # ---- password change (Phase 13) ----

    def change_password(self, user_id: str, current_password: str, new_password: str) -> None:
        user = self.repo.get_by_id(user_id)
        if user is None:
            raise AuthError("User not found.")

        is_valid, _ = verify_password(current_password, user.password_hash)
        if not is_valid:
            security_logger.warning("security_event=password_change_failed user_id=%s reason=bad_current_password", user_id)
            raise AuthError("Current password is incorrect.")

        self.repo.update_password_hash(user, hash_password(new_password))
        # Documented security behavior (Phase 13): a password change revokes
        # every existing refresh session, so a session established before
        # the change (e.g. on a device that's no longer trusted) cannot
        # continue to obtain new access tokens.
        revoked = self.refresh_repo.revoke_all_for_user(user_id)
        self.db.commit()
        security_logger.info("security_event=password_change user_id=%s sessions_revoked=%s", user_id, revoked)
