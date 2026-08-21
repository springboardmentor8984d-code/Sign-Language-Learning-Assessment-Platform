"""
refresh_token_repository.py
------------------------------
Sprint 4 / Phase 9: all direct database access for `RefreshToken` rows.
Only ever stores/looks up the SHA-256 hash of a refresh token, never
the raw value - see app/core/security.py.
"""

from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.database.models import RefreshToken


class RefreshTokenRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, *, user_id: str, token_hash: str, expires_at: datetime, user_agent: str | None = None) -> RefreshToken:
        row = RefreshToken(user_id=user_id, token_hash=token_hash, expires_at=expires_at, user_agent=user_agent)
        self.db.add(row)
        self.db.flush()
        return row

    def get_by_hash(self, token_hash: str) -> RefreshToken | None:
        return self.db.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        ).scalar_one_or_none()

    def is_valid(self, row: RefreshToken) -> bool:
        if row is None:
            return False
        if row.revoked_at is not None:
            return False
        return row.expires_at > datetime.now(timezone.utc)

    def mark_used(self, row: RefreshToken) -> None:
        row.last_used_at = datetime.now(timezone.utc)
        self.db.flush()

    def revoke(self, row: RefreshToken) -> None:
        if row.revoked_at is None:
            row.revoked_at = datetime.now(timezone.utc)
            self.db.flush()

    def rotate(self, old_row: RefreshToken, new_row: RefreshToken) -> None:
        """Phase 8: rotation - the old token is revoked and permanently
        linked to whichever token replaced it, so a later replay of the
        old (already-used) token is distinguishable from a stolen one
        that was never legitimately used - see AuthService.refresh()."""
        old_row.revoked_at = datetime.now(timezone.utc)
        old_row.replaced_by_id = new_row.id
        self.db.flush()

    def revoke_all_for_user(self, user_id: str) -> int:
        """Phase 10/13/14: logout-all, post-password-change, and account
        deactivation all funnel through this - every active session for
        the user is revoked in one statement."""
        result = self.db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=datetime.now(timezone.utc))
        )
        self.db.flush()
        return result.rowcount or 0
