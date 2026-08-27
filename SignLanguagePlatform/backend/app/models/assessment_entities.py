"""
Assessment domain models.

These are conceptually distinct from the existing `Attempt` table (which
records individual practice-mode gesture attempts): an `Assessment` is a
configured TEST (either admin-created or the learner's own ad-hoc
self-assessment) made of several `AssessmentQuestion`s, and taking it
produces one `AssessmentAttempt` containing several `AssessmentAnswer`s.

Nothing here duplicates the existing hand-only ML pipeline or the
practice-mode Attempt/PracticeSession tables -- an AssessmentAnswer for a
PRACTICE-type question is scored using the exact same PredictionEngine /
AssessmentEngine already used everywhere else (see
services/assessment/learner_assessment_service.py).
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def _uuid() -> str:
    return str(uuid.uuid4())


# --- Assessment type + status constants (plain strings -- see User.role
# for why this project avoids DB-level enums). ---
ASSESSMENT_TYPE_PICTURE = "picture"
ASSESSMENT_TYPE_PRACTICE = "practice"

ASSESSMENT_STATUS_DRAFT = "draft"
ASSESSMENT_STATUS_PUBLISHED = "published"
ASSESSMENT_STATUS_UNPUBLISHED = "unpublished"

# A learner's own ad-hoc self-assessment (Part 4 of the spec) is
# represented as a real Assessment row with created_by=None and
# is_self_assessment=True, rather than a parallel data model -- it flows
# through the exact same attempt/answer/scoring/certificate machinery as
# an admin-authored one.


class Assessment(Base):
    __tablename__ = "assessments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    type: Mapped[str] = mapped_column(String(20), nullable=False, default=ASSESSMENT_TYPE_PRACTICE)
    passing_score: Mapped[float] = mapped_column(Float, nullable=False, default=75.0)
    question_count: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    time_limit_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    randomize_questions: Mapped[bool] = mapped_column(Boolean, default=True)
    randomize_options: Mapped[bool] = mapped_column(Boolean, default=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default=ASSESSMENT_STATUS_DRAFT)
    is_self_assessment: Mapped[bool] = mapped_column(Boolean, default=False)

    created_by: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    questions = relationship(
        "AssessmentQuestion",
        back_populates="assessment",
        cascade="all, delete-orphan",
        order_by="AssessmentQuestion.order",
    )
    attempts = relationship(
        "AssessmentAttempt", back_populates="assessment", cascade="all, delete-orphan"
    )


class AssessmentQuestion(Base):
    """One configured question within an Assessment.

    For PICTURE assessments: `image_label` (the gesture shown) + `options`
    (comma-separated candidate letters) + `correct_answer` are all set --
    the learner picks from multiple choice, no camera involved.

    For PRACTICE assessments: only `gesture` (the label the learner must
    perform) is set -- `options`/`correct_answer`/`image_label` stay NULL.
    The reference image is deliberately NEVER exposed to the learner for
    this type (enforced in the API layer, not just the frontend).
    """

    __tablename__ = "assessment_questions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    assessment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("assessments.id"), nullable=False
    )
    order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # PRACTICE-type: the gesture the learner must perform in front of the camera.
    gesture: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    # PICTURE-type: the gesture shown in the image + multiple-choice options.
    image_label: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    options: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)  # comma-separated
    correct_answer: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    assessment = relationship("Assessment", back_populates="questions")
    answers = relationship("AssessmentAnswer", back_populates="question", cascade="all, delete-orphan")

    def options_list(self) -> list[str]:
        return [o.strip() for o in (self.options or "").split(",") if o.strip()]


class AssessmentAttempt(Base):
    """One learner's full run through an Assessment (start -> completion)."""

    __tablename__ = "assessment_attempts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    assessment_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("assessments.id"), nullable=False
    )

    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    passed: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True)
    total_questions: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    correct_answers: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    incorrect_answers: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    average_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    average_response_time: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Snapshot of the assessment's passing score at the time this attempt
    # was scored, so changing the assessment's config later never
    # retroactively changes a past attempt's pass/fail result.
    passing_score_snapshot: Mapped[float] = mapped_column(Float, nullable=False, default=75.0)

    # The randomized/selected question order actually served to this
    # learner (comma-separated gesture/label sequence) -- lets "next
    # question" be deterministic across requests without re-randomizing.
    question_sequence: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="assessment_attempts")
    assessment = relationship("Assessment", back_populates="attempts")
    answers = relationship(
        "AssessmentAnswer",
        back_populates="attempt",
        cascade="all, delete-orphan",
        order_by="AssessmentAnswer.question_order",
    )
    certificate = relationship(
        "Certificate", back_populates="assessment_attempt", uselist=False, cascade="all, delete-orphan"
    )

    def is_complete(self) -> bool:
        return self.completed_at is not None


class AssessmentAnswer(Base):
    """One answered question within an AssessmentAttempt."""

    __tablename__ = "assessment_answers"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    attempt_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("assessment_attempts.id"), nullable=False
    )
    question_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("assessment_questions.id"), nullable=False
    )
    question_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    expected_gesture: Mapped[str] = mapped_column(String(20), nullable=False)
    # PRACTICE-type: the model's predicted label. PICTURE-type: the
    # learner's selected multiple-choice option.
    predicted_or_selected: Mapped[str] = mapped_column(String(20), nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)

    confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    response_time_seconds: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    stability_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    feedback_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    attempt = relationship("AssessmentAttempt", back_populates="answers")
    question = relationship("AssessmentQuestion", back_populates="answers")
