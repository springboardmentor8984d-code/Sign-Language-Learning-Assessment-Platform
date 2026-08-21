"""
models.py
-----------
Sprint 3 / Phases 5-8: core relational entities.

Modern SQLAlchemy 2.x style throughout (Mapped[...]/mapped_column,
not the legacy Column()-only style).

Design decisions worth knowing before reading the classes below:

1. **IDs**: Course/CourseModule/Lesson keep the same string/int ids
   Sprint 2's in-memory content already used (e.g. course id
   "asl-alphabet-fundamentals", lesson id 1-26) - these are real
   primary keys now, not incidental. This is what let Sprint 3 avoid
   touching SessionResponse/AttemptRecord/every route that already
   treats lesson_id as a plain int. User/PracticeSession/AssessmentRecord/
   LearnerLessonProgress are new tables with their own natural key
   choices (UUID strings for User/PracticeSession, matching the
   existing JSON id format; plain autoincrement ints elsewhere).

2. **What's stored vs. derived** (Phase 5's explicit ask, most
   relevant on LearnerLessonProgress and PracticeSession): a value is
   stored ONLY if it can't be correctly computed from other rows.
   `PracticeSession` has no `attempt_count` column - it's
   `COUNT(assessment_records)` via `ProgressRepository`/`PracticeRepository`,
   computed at read time, so it can never drift from reality.
   `LearnerLessonProgress` stores only `viewed_at`/`last_practiced_at`
   (neither could be correctly derived from anything else) -
   `status`/`attempts`/`accuracy`/`best_score` are all derived from
   `AssessmentRecord` at query time. See docs/database_architecture.md
   for the full reasoning.

3. **recognition_available is a stored snapshot, not a live
   computation** - Sprint 2's `recognition_support.py` computed this
   from the model's real `classes_` at every app startup. Sprint 3
   still uses that exact logic, but only at seed time (see
   `scripts/seed_courses.py`) - the column here is what that
   computation produced the last time the seed ran. This trades
   perfect always-current accuracy for a normal, indexed, queryable
   column - documented explicitly so it's never mistaken for a live
   guarantee.

4. **Cascade behavior** (Phase 7): deleting a Course/Module/Lesson
   never cascades to AssessmentRecord/PracticeSession - historical
   assessment data must survive content edits. Deleting a User DOES
   cascade to their own sessions/records/progress (a user's own data
   deleting with their account is expected and correct); nothing else
   cascades from a User delete onto shared content.
"""

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean, DateTime, Enum, Float, ForeignKey, Index, Integer, String, Text,
    UniqueConstraint, func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class UserRole(str, enum.Enum):
    """Phase 6: SRS roles. Only Learner is actually enforced/used anywhere
    this sprint - the others exist so Sprint 4's RBAC has a real column
    to authorize against instead of adding one then."""
    learner = "learner"
    instructor = "instructor"
    accessibility_trainer = "accessibility_trainer"
    administrator = "administrator"


class RecognitionMode(str, enum.Enum):
    static = "static"
    dynamic = "dynamic"


class SessionStatus(str, enum.Enum):
    active = "active"
    completed = "completed"


class TimestampMixin:
    """Phase 27: UTC, timezone-aware timestamps everywhere - server-side
    defaults (func.now()) so every row gets a consistent, DB-generated
    value regardless of which process/timezone wrote it."""
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole, name="user_role"), nullable=False, default=UserRole.learner)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    learner_profile: Mapped["LearnerProfile"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    practice_sessions: Mapped[list["PracticeSession"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    assessment_records: Mapped[list["AssessmentRecord"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    lesson_progress: Mapped[list["LearnerLessonProgress"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class RefreshToken(Base, TimestampMixin):
    """
    Sprint 4 / Phase 9: server-side refresh session. Only the SHA-256
    hash of the raw token is ever stored (`token_hash`) - see
    app/core/security.py. Supports the full lifecycle Phase 8 asks for:
    expiration (`expires_at`), revocation (`revoked_at`), and rotation
    (`replaced_by_id` links an old row to the row that replaced it, so
    reuse of an already-rotated token is detectable and treated as a
    signal to revoke the whole chain - see AuthService.refresh()).
    """
    __tablename__ = "refresh_tokens"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    replaced_by_id: Mapped[str | None] = mapped_column(
        UUID(as_uuid=False), ForeignKey("refresh_tokens.id", ondelete="SET NULL"), nullable=True
    )
    user_agent: Mapped[str | None] = mapped_column(String(255), nullable=True)

    user: Mapped["User"] = relationship()


class StaffLearnerAssignment(Base, TimestampMixin):
    """
    Sprint 4 / Phases 17-18: a single generic assignment table shared by
    both Instructor and Accessibility Trainer roles, rather than two
    near-identical tables - the relationship being modeled ("this staff
    user may view that learner's data") is identical for both roles;
    the distinction between the two roles already lives on `User.role`
    and is enforced separately by the RBAC dependencies, so duplicating
    the table would only duplicate the same query logic twice. See
    docs/authentication_architecture.md §Assignment Model.
    """
    __tablename__ = "staff_learner_assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    staff_user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    learner_user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    staff_user: Mapped["User"] = relationship(foreign_keys=[staff_user_id])
    learner_user: Mapped["User"] = relationship(foreign_keys=[learner_user_id])

    __table_args__ = (
        UniqueConstraint("staff_user_id", "learner_user_id", name="uq_staff_learner_assignments_pair"),
    )


class LearnerProfile(Base, TimestampMixin):
    __tablename__ = "learner_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(
        UUID(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    learning_level: Mapped[str | None] = mapped_column(String(50), nullable=True)
    preferred_language: Mapped[str] = mapped_column(String(20), nullable=False, default="en-US")
    learning_goals: Mapped[str | None] = mapped_column(Text, nullable=True)

    user: Mapped["User"] = relationship(back_populates="learner_profile")


class Course(Base, TimestampMixin):
    __tablename__ = "courses"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(50), nullable=False)
    language: Mapped[str] = mapped_column(String(20), nullable=False, default="en-US")
    estimated_duration: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    learning_objectives: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)

    modules: Mapped[list["CourseModule"]] = relationship(
        back_populates="course", cascade="all, delete-orphan", order_by="CourseModule.display_order"
    )


class CourseModule(Base, TimestampMixin):
    __tablename__ = "course_modules"

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    course_id: Mapped[str] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    display_order: Mapped[int] = mapped_column(Integer, nullable=False)

    course: Mapped["Course"] = relationship(back_populates="modules")
    lessons: Mapped[list["Lesson"]] = relationship(
        back_populates="module", cascade="all, delete-orphan", order_by="Lesson.display_order"
    )


class Lesson(Base, TimestampMixin):
    __tablename__ = "lessons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)  # Sprint 2's 1-26 A-Z ids
    module_id: Mapped[str] = mapped_column(ForeignKey("course_modules.id", ondelete="CASCADE"), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    sign: Mapped[str] = mapped_column(String(10), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    meaning: Mapped[str] = mapped_column(Text, nullable=False, default="")
    instructions: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    difficulty: Mapped[str] = mapped_column(String(50), nullable=False)
    content_type: Mapped[str] = mapped_column(String(50), nullable=False, default="fingerspelling_letter")
    recognition_mode: Mapped[RecognitionMode] = mapped_column(Enum(RecognitionMode, name="recognition_mode"), nullable=False)
    recognition_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)  # snapshot - see module docstring #3
    model_label: Mapped[str | None] = mapped_column(String(10), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False)
    practice_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    learning_objectives: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    expected_fingers: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    media_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    video_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    module: Mapped["CourseModule"] = relationship(back_populates="lessons")
    # Deliberately NO cascade="delete-orphan" here (Phase 7): historical
    # sessions/assessments/progress must survive a lesson being edited or
    # removed from the course, so these relationships are read-only
    # convenience joins, not cascade-linked.
    practice_sessions: Mapped[list["PracticeSession"]] = relationship(back_populates="lesson")
    assessment_records: Mapped[list["AssessmentRecord"]] = relationship(back_populates="lesson")


class PracticeSession(Base, TimestampMixin):
    __tablename__ = "practice_sessions"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    course_id: Mapped[str | None] = mapped_column(ForeignKey("courses.id", ondelete="SET NULL"), nullable=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="RESTRICT"), nullable=False, index=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[SessionStatus] = mapped_column(
        Enum(SessionStatus, name="session_status"), nullable=False, default=SessionStatus.active
    )
    # No attempt_count column (Phase 5's explicit warning) - see
    # PracticeRepository.count_attempts(), computed via COUNT(*) on
    # assessment_records instead.

    user: Mapped["User"] = relationship(back_populates="practice_sessions")
    lesson: Mapped["Lesson"] = relationship(back_populates="practice_sessions")
    assessment_records: Mapped[list["AssessmentRecord"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class AssessmentRecord(Base, TimestampMixin):
    __tablename__ = "assessment_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("practice_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="RESTRICT"), nullable=False, index=True)
    expected_gesture: Mapped[str] = mapped_column(String(10), nullable=False)
    predicted_gesture: Mapped[str | None] = mapped_column(String(10), nullable=True)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    inference_time_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    time_taken_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    stability_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    unstable_frame_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    overall_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    feedback: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)
    # Explicitly NOT stored (Phase 5/13): raw landmark vectors, webcam frames.

    # --- Sprint 5: Sign Accuracy Assessment + Explainable Feedback ---
    # `confidence` above IS classification_confidence (Phase 1's distinct
    # concept) - kept under its original column name for backward
    # compatibility; gesture_quality_score is the new, separate,
    # geometry-derived metric that must never be confused with it.
    gesture_quality_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    assessment_state: Mapped[str | None] = mapped_column(String(30), nullable=True)  # Phase 12 state machine value
    primary_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Phase 17: component scores + detected issues are per-attempt,
    # variable-shape, and never queried by individual sub-field - JSONB
    # is the right fit here rather than a column per component/issue.
    component_scores: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    detected_issues: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    # Phase 18: reproducibility - which model/profiles/engine version produced this score.
    model_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    reference_profile_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    assessment_engine_version: Mapped[str | None] = mapped_column(String(50), nullable=True)

    __table_args__ = (
        Index("ix_assessment_records_user_created", "user_id", "created_at"),
        Index("ix_assessment_records_lesson_created", "lesson_id", "created_at"),
    )

    session: Mapped["PracticeSession"] = relationship(back_populates="assessment_records")
    user: Mapped["User"] = relationship(back_populates="assessment_records")
    lesson: Mapped["Lesson"] = relationship(back_populates="assessment_records")


class LearnerLessonProgress(Base, TimestampMixin):
    __tablename__ = "learner_lesson_progress"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="RESTRICT"), nullable=False, index=True)
    viewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_practiced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # status/attempts/correct_attempts/best_score/average_score are
    # DERIVED from AssessmentRecord at query time (ProgressRepository),
    # not stored here - see module docstring #2 for why.

    __table_args__ = (UniqueConstraint("user_id", "lesson_id", name="uq_learner_lesson_progress_user_lesson"),)

    user: Mapped["User"] = relationship(back_populates="lesson_progress")
    lesson: Mapped["Lesson"] = relationship()


class LearnerStaffNote(Base, TimestampMixin):
    """
    Sprint 7 / Phase 13: a staff-authored note about a learner, kept
    strictly separate from AI-generated recommendations/analytics -
    provenance (`author_id`, `author_role`) is always recorded, and
    nothing here ever feeds back into or modifies an algorithmic score.

    Visibility (Phase 13's explicit "document whether learner-visible"
    requirement): STAFF-ONLY. Not exposed on any learner-facing route
    in this sprint - see docs/instructor_dashboard.md and
    docs/accessibility_trainer_dashboard.md for the documented reasoning
    (a staff note may reference sensitive coaching context not
    appropriate to surface to the learner without a review step, which
    is out of scope this sprint).
    """
    __tablename__ = "learner_staff_notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    learner_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    author_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    author_role: Mapped[str] = mapped_column(String(30), nullable=False)  # snapshot at write time - see docstring below
    note: Mapped[str] = mapped_column(Text, nullable=False)

    learner: Mapped["User"] = relationship(foreign_keys=[learner_id])
    author: Mapped["User"] = relationship(foreign_keys=[author_id])

    # author_role is intentionally a snapshot (not re-derived from
    # User.role at read time) - if an author's role changes later
    # (promoted/reassigned), a historical note should still show the
    # role they actually held when they wrote it.


class AuditLog(Base):
    """
    Sprint 7 / Phase 25-26: an append-only record of administrative
    actions. No `updated_at`/UPDATE path exists anywhere in the
    codebase for this table on purpose (Phase 26: "normal application
    users must not edit/delete audit records" - there is no
    PUT/DELETE /admin/audit-log route, by omission, not by a guard
    that could be bypassed).
    """
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    log_metadata: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)  # never passwords/tokens - see docs/audit_logging.md
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    actor: Mapped["User | None"] = relationship()


# =============================================================================
# Sprint 8: Formal Assessment + Certification
# =============================================================================
#
# Deliberately parallel, NOT layered onto Sprint 3/5's PracticeSession /
# AssessmentRecord (see docs/certification_assessment_audit.md §2 for why).
# Status/state fields below use plain String columns rather than Postgres
# ENUM types, matching the existing precedent set by
# `AssessmentRecord.assessment_state` (Sprint 5) - avoids ALTER TYPE
# migrations if a new status value is ever needed.


class AssessmentDefinition(Base, TimestampMixin):
    """
    Sprint 8 / Phase 2, 4, 38: a formal, controlled exam definition tied
    to a course - distinct from Sprint 5's `AssessmentRecord` (one scored
    practice attempt) and from Sprint 6's SRS performance score.

    Phase 38 (immutability): once an attempt has been taken against a
    definition, this row's `passing_score`/items must not be edited in
    a way that silently rewrites the meaning of historical scores.
    Rather than full definition versioning (a new row + `version` bump
    on every edit), Sprint 8 takes the simpler, equally production-safe
    "snapshot into the attempt" approach: `AssessmentAttempt.
    passing_score_snapshot` freezes the passing threshold that was
    actually in effect when that attempt was scored. Items are only
    editable while `has_attempts` is false (enforced in the service
    layer, not here) - see docs/formal_assessment.md §Immutability.
    """
    __tablename__ = "assessment_definitions"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    course_id: Mapped[str] = mapped_column(ForeignKey("courses.id", ondelete="RESTRICT"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    assessment_type: Mapped[str] = mapped_column(String(50), nullable=False, default="final_course_assessment")
    passing_score: Mapped[float] = mapped_column(Float, nullable=False, default=70.0)
    max_attempts: Mapped[int | None] = mapped_column(Integer, nullable=True)  # Phase 15: null = unlimited, documented
    time_limit_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)  # Phase 16: null = untimed
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    definition_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    course: Mapped["Course"] = relationship()
    items: Mapped[list["AssessmentItem"]] = relationship(
        back_populates="assessment", cascade="all, delete-orphan", order_by="AssessmentItem.display_order"
    )


class AssessmentItem(Base, TimestampMixin):
    """
    Sprint 8 / Phase 2, 4: one required sign within a formal assessment.
    `lesson_id` must reference a lesson whose `recognition_mode` is
    `static` and `recognition_available`/`practice_enabled` are true -
    enforced in the service layer at creation time (Phase 4: never
    silently include a dynamic/unsupported sign as an AI-machine-scored
    item - see docs/formal_assessment.md §Supported Items).
    """
    __tablename__ = "assessment_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assessment_id: Mapped[str] = mapped_column(ForeignKey("assessment_definitions.id", ondelete="CASCADE"), nullable=False, index=True)
    lesson_id: Mapped[int] = mapped_column(ForeignKey("lessons.id", ondelete="RESTRICT"), nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False)
    weight: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    __table_args__ = (UniqueConstraint("assessment_id", "display_order", name="uq_assessment_items_order"),)

    assessment: Mapped["AssessmentDefinition"] = relationship(back_populates="items")
    lesson: Mapped["Lesson"] = relationship()


class AssessmentAttempt(Base, TimestampMixin):
    """
    Sprint 8 / Phase 2-3, 16, 38: one learner's controlled exam attempt.

    `status` values (Phase 3 - explicit, validated transitions, never
    booleans): IN_PROGRESS, SUBMITTED, PASSED, FAILED, EXPIRED,
    CANCELLED. Allowed transitions are enforced in
    `FormalAssessmentService`, not here (see docs/formal_assessment.md
    §Lifecycle for the full transition table).

    `expires_at` (Phase 16) is computed and persisted at start time from
    the server clock + the definition's `time_limit_seconds` - never
    recomputed from a client-supplied duration. Every subsequent
    request checks `datetime.now(UTC) > expires_at` server-side; the
    frontend's countdown is UI only.
    """
    __tablename__ = "assessment_attempts"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    assessment_id: Mapped[str] = mapped_column(ForeignKey("assessment_definitions.id", ondelete="RESTRICT"), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="IN_PROGRESS")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    score: Mapped[float | None] = mapped_column(Float, nullable=True)
    passed: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    duration_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    assessment_engine_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    # Phase 38: the passing threshold actually in effect for THIS attempt -
    # frozen at start time so a later admin edit to the definition never
    # rewrites this attempt's historical pass/fail meaning.
    passing_score_snapshot: Mapped[float] = mapped_column(Float, nullable=False)
    # Phase 6: server-selected item order, persisted for reproducibility -
    # a list of assessment_item ids in presentation order.
    item_order: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)

    __table_args__ = (
        UniqueConstraint("user_id", "assessment_id", "attempt_number", name="uq_assessment_attempts_user_assessment_number"),
        Index("ix_assessment_attempts_user_assessment", "user_id", "assessment_id"),
    )

    assessment: Mapped["AssessmentDefinition"] = relationship()
    user: Mapped["User"] = relationship()
    item_results: Mapped[list["AssessmentItemResult"]] = relationship(
        back_populates="attempt", cascade="all, delete-orphan"
    )


class AssessmentItemResult(Base, TimestampMixin):
    """
    Sprint 8 / Phase 2, 9-11: the trusted, server-computed result of one
    assessment item, produced by the SAME AI engine call chain as
    Sprint 5's practice attempts (GestureService.predict() ->
    assessment_engine.assess()) - see FormalAssessmentService. Every
    field here is written by the backend from that engine's real
    output; none of it is ever accepted from a request body (Phase 9's
    explicit prohibition - see api/assessments.py).
    """
    __tablename__ = "assessment_item_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    attempt_id: Mapped[str] = mapped_column(ForeignKey("assessment_attempts.id", ondelete="CASCADE"), nullable=False, index=True)
    assessment_item_id: Mapped[int] = mapped_column(ForeignKey("assessment_items.id", ondelete="RESTRICT"), nullable=False)
    expected_gesture: Mapped[str] = mapped_column(String(10), nullable=False)
    predicted_gesture: Mapped[str | None] = mapped_column(String(10), nullable=True)
    classification_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    gesture_quality_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    stability_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    item_score: Mapped[float] = mapped_column(Float, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    assessment_state: Mapped[str | None] = mapped_column(String(30), nullable=True)

    # Phase 10: one scored result per (attempt, item) - a retried HTTP
    # request for an already-accepted item can never create a second row.
    __table_args__ = (UniqueConstraint("attempt_id", "assessment_item_id", name="uq_item_results_attempt_item"),)

    attempt: Mapped["AssessmentAttempt"] = relationship(back_populates="item_results")
    item: Mapped["AssessmentItem"] = relationship()


class Certificate(Base, TimestampMixin):
    """
    Sprint 8 / Phase 19-23: a persistent, issued course-completion
    certificate. `certificate_number` is a human-shareable identifier
    (Phase 22); `verification_code` is the unguessable secret used for
    public lookup (Phase 23) - the two are deliberately different
    strings serving different purposes (see docs/certification.md
    §Verification Code Strategy for why one alone isn't reused for both
    roles).

    Idempotent issuance (Phase 21, 41, 43): the unique constraint below
    is the last-line database guarantee against a double-submitted
    "Issue Certificate" request for the SAME passing attempt; the
    service layer additionally checks for an existing ACTIVE certificate
    for the same (user, course) before creating a new one at all (a
    learner passing a LATER retake attempt is a legitimate, separate
    issuance event, not a duplicate - see docs/certification.md
    §Issuance for the full policy).
    """
    __tablename__ = "certificates"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid.uuid4()))
    certificate_number: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    verification_code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    course_id: Mapped[str] = mapped_column(ForeignKey("courses.id", ondelete="RESTRICT"), nullable=False, index=True)
    assessment_attempt_id: Mapped[str] = mapped_column(ForeignKey("assessment_attempts.id", ondelete="RESTRICT"), nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVE")  # ACTIVE | REVOKED | SUPERSEDED
    performance_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    certificate_version: Mapped[str] = mapped_column(String(20), nullable=False, default="v1")
    pdf_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revocation_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    revoked_by_user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    __table_args__ = (
        UniqueConstraint(
            "user_id", "course_id", "assessment_attempt_id", name="uq_certificates_user_course_attempt"
        ),
    )

    user: Mapped["User"] = relationship(foreign_keys=[user_id])
    course: Mapped["Course"] = relationship()
    assessment_attempt: Mapped["AssessmentAttempt"] = relationship()
    revoked_by: Mapped["User | None"] = relationship(foreign_keys=[revoked_by_user_id])
