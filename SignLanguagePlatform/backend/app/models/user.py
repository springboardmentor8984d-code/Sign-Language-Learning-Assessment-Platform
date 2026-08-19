from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def _uuid() -> str:
    return str(uuid.uuid4())


# Plain strings (not a DB-level enum) so SQLite/Postgres both work with the
# same additive-migration story the rest of this project uses, and so new
# roles can be added later without an ALTER TYPE migration.
ROLE_LEARNER = "learner"
ROLE_INSTRUCTOR = "instructor"
ROLE_ACCESSIBILITY_TRAINER = "accessibility_trainer"
ROLE_ADMIN = "admin"

ALL_ROLES = (ROLE_LEARNER, ROLE_INSTRUCTOR, ROLE_ACCESSIBILITY_TRAINER, ROLE_ADMIN)
STAFF_ROLES = (ROLE_INSTRUCTOR, ROLE_ACCESSIBILITY_TRAINER, ROLE_ADMIN)

ROLE_DISPLAY_NAMES = {
    ROLE_LEARNER: "Learner",
    ROLE_INSTRUCTOR: "Instructor",
    ROLE_ACCESSIBILITY_TRAINER: "Accessibility Trainer",
    ROLE_ADMIN: "Administrator",
}


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    # Nullable-safe additive column (see database/session.py migration) --
    # existing rows backfill to "learner" so no historical account is
    # silently promoted to admin.
    role: Mapped[str] = mapped_column(String(20), nullable=False, default=ROLE_LEARNER)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    attempts = relationship("Attempt", back_populates="user", cascade="all, delete-orphan")
    practice_sessions = relationship(
        "PracticeSession", back_populates="user", cascade="all, delete-orphan"
    )
    assessment_attempts = relationship(
        "AssessmentAttempt", back_populates="user", cascade="all, delete-orphan"
    )
    certificates = relationship("Certificate", back_populates="user", cascade="all, delete-orphan")

    @property
    def is_admin(self) -> bool:
        return self.role == ROLE_ADMIN

    @property
    def is_staff(self) -> bool:
        return self.role in STAFF_ROLES
