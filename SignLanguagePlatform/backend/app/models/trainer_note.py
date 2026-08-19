"""
TrainerNote -- guidance/feedback a staff member (typically an Accessibility
Trainer) leaves on a specific learner's profile (spec: "Add guidance/
feedback", "Provide personalized guidance").
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class TrainerNote(Base):
    __tablename__ = "trainer_notes"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    learner_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    author_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    author_name: Mapped[str] = mapped_column(String(120), nullable=False)  # snapshot, survives author deletion
    message: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    learner = relationship("User", foreign_keys=[learner_id])
