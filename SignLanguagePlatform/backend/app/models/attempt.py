from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class Attempt(Base):
    """
    A single scored attempt: the learner was shown `expected_label`, the AI
    engine predicted `predicted_label` from their handshape, and we recorded
    whether that was correct along with confidence + timing. This is the one
    table nearly everything else (assessment scoring, analytics, reports) is
    derived from.

    The `source` column distinguishes attempts produced by the original
    manual single-frame "Check" flow (source="manual", every field below
    nullable-new-column stays NULL) from attempts produced by the newer
    real-time stable-gesture pipeline (source="realtime", which populates
    the extended timing/stability/scoring columns). Old rows are never
    fabricated -- their new columns simply stay NULL, exactly as they were
    before this pipeline existed.
    """

    __tablename__ = "attempts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    session_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("practice_sessions.id"), nullable=True
    )

    expected_label: Mapped[str] = mapped_column(String(20), nullable=False)
    predicted_label: Mapped[str] = mapped_column(String(20), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    inference_time: Mapped[float] = mapped_column(Float, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    # --- Extended real-time assessment fields (nullable; NULL for legacy /
    # manual-flow rows so old data is never overwritten with fabricated
    # values -- see mentor requirement #24). ---
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="manual")
    completion_time: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    unstable_frame_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    invalid_frame_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    gesture_stability_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    hand_shape_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    overall_assessment_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    stable_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    feedback_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    user = relationship("User", back_populates="attempts")
    session = relationship("PracticeSession", back_populates="attempts")
