"""
profile_repository.py
------------------------
Sprint 4 / Phase 12: direct database access for `LearnerProfile` rows.

No profile row is created at registration time (registration only
creates the `User` row) - a profile is lazily created on first access
via `get_or_create`, with the same defaults the column definitions
already specify (`preferred_language="en-US"`). This avoids a second
write inside the registration transaction for a row most users won't
touch immediately, while still guaranteeing GET /profile never 404s
for a real user.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import LearnerProfile


class ProfileRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_user_id(self, user_id: str) -> LearnerProfile | None:
        return self.db.execute(
            select(LearnerProfile).where(LearnerProfile.user_id == user_id)
        ).scalar_one_or_none()

    def get_or_create(self, user_id: str) -> LearnerProfile:
        profile = self.get_by_user_id(user_id)
        if profile is not None:
            return profile
        profile = LearnerProfile(user_id=user_id)
        self.db.add(profile)
        self.db.flush()
        return profile

    def update(self, profile: LearnerProfile, **fields) -> LearnerProfile:
        """Only ever called with fields that already went through
        ProfileUpdateRequest's explicit allow-list schema - see
        api/profile.py. Ignores None values so a partial PATCH doesn't
        overwrite existing fields with null."""
        for key, value in fields.items():
            if value is not None:
                setattr(profile, key, value)
        self.db.flush()
        return profile
