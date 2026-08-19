from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class PracticeSession(Base):
    """
    Groups a run of consecutive attempts together (one 'Start Practice' ->
    close of the Practice Screen) so the frontend can show session-level
    accuracy, attempt counts, and so daily-streak analytics can tell distinct
    practice sessions apart from a raw attempt log.
    """

    __tablename__ = "practice_sessions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    unit: Mapped[str] = mapped_column(String(50), default="alphabet")  # e.g. "alphabet", "numbers"
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    ended_at: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    total_attempts: Mapped[int] = mapped_column(Integer, default=0)
    correct_attempts: Mapped[int] = mapped_column(Integer, default=0)

    user = relationship("User", back_populates="practice_sessions")
    attempts = relationship("Attempt", back_populates="session", cascade="all, delete-orphan")
