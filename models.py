"""
Database schema (SQLAlchemy ORM models).

Maps directly onto Module 1 (Auth & Roles) and Module 2 (Learner Profile
Management) from the project spec. Everything downstream (assessment,
feedback, analytics, reports) reads and writes through these tables instead
of the old assessment_history.json / learner_profile.json flat files.
"""
import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Column, Integer, String, Boolean, Float, DateTime, ForeignKey,
    Enum as SAEnum, UniqueConstraint,
)
from sqlalchemy.orm import relationship

from database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class UserRole(str, enum.Enum):
    learner = "learner"
    instructor = "instructor"
    accessibility_trainer = "accessibility_trainer"
    admin = "admin"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(SAEnum(UserRole), default=UserRole.learner, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)

    profile = relationship(
        "LearnerProfile", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    assessments = relationship(
        "AssessmentRecord", back_populates="user", cascade="all, delete-orphan"
    )


class LearnerProfile(Base):
    """One row per learner. Instructors/trainers/admins don't get one."""
    __tablename__ = "learner_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    total_practice_sessions = Column(Integer, default=0)
    total_attempts = Column(Integer, default=0)

    user = relationship("User", back_populates="profile")
    alphabet_stats = relationship(
        "AlphabetStat", back_populates="profile", cascade="all, delete-orphan"
    )


class AlphabetStat(Base):
    """Per-letter mastery tracking — same fields as the old learner_profile.json,
    just keyed by profile_id instead of living in one shared file."""
    __tablename__ = "alphabet_stats"

    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("learner_profiles.id"), nullable=False)
    letter = Column(String(1), nullable=False)
    attempts = Column(Integer, default=0)
    correct = Column(Integer, default=0)
    consecutive_correct = Column(Integer, default=0)
    consecutive_incorrect = Column(Integer, default=0)
    avg_confidence = Column(Float, default=0.0)
    last_practiced = Column(DateTime, nullable=True)

    profile = relationship("LearnerProfile", back_populates="alphabet_stats")


class AssessmentRecord(Base):
    """One row per attempt. Replaces assessment_history.json."""
    __tablename__ = "assessment_records"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    timestamp = Column(DateTime, default=utcnow)
    expected_gesture = Column(String, nullable=False)
    predicted_gesture = Column(String, nullable=True)
    is_correct = Column(Boolean, nullable=False)
    confidence_score = Column(Float, default=0.0)
    response_time_ms = Column(Float, default=0.0)

    user = relationship("User", back_populates="assessments")


# ============================================================
# Course & Lesson Management (spec Module 3)
# ============================================================

class CourseCategory(str, enum.Enum):
    beginner_sign_language = "beginner_sign_language"
    intermediate_sign_language = "intermediate_sign_language"
    advanced_sign_language = "advanced_sign_language"
    everyday_communication = "everyday_communication"
    educational_vocabulary = "educational_vocabulary"
    professional_communication = "professional_communication"


class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(String, default="")
    category = Column(SAEnum(CourseCategory), nullable=False)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    is_published = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)

    lessons = relationship(
        "Lesson", back_populates="course", cascade="all, delete-orphan",
        order_by="Lesson.order_index",
    )
    enrollments = relationship(
        "Enrollment", back_populates="course", cascade="all, delete-orphan"
    )


class Lesson(Base):
    """A lesson targets a specific subset of letters (e.g. 'A,B,C,D,E') —
    this is what lets the practice loop stay scoped to 'what this lesson
    teaches' instead of the free-practice global queue."""
    __tablename__ = "lessons"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(String, default="")
    order_index = Column(Integer, default=0)
    target_letters = Column(String, nullable=False)  # comma-separated, e.g. "A,B,C,D,E"

    course = relationship("Course", back_populates="lessons")


class Enrollment(Base):
    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("user_id", "course_id", name="uq_user_course"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    enrolled_at = Column(DateTime, default=utcnow)

    user = relationship("User")
    course = relationship("Course", back_populates="enrollments")


class Certificate(Base):
    """Issued once a learner's course progress crosses CERTIFICATION_THRESHOLD
    (see services/certification_service.py)."""
    __tablename__ = "certificates"
    __table_args__ = (UniqueConstraint("user_id", "course_id", name="uq_cert_user_course"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id"), nullable=False)
    score_percent = Column(Float, nullable=False)
    issued_at = Column(DateTime, default=utcnow)

    user = relationship("User")
    course = relationship("Course")
