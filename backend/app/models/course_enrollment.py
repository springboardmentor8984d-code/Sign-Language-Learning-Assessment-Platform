from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, UniqueConstraint
from backend.app.database.base import Base


class CourseEnrollment(Base):

    __tablename__ = "course_enrollments"

    enrollment_id = Column(Integer, primary_key=True, autoincrement=True)

    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)

    course_id = Column(Integer, ForeignKey("courses.course_id"), nullable=False)

    enrolled_at = Column(DateTime, default=datetime.utcnow)

    # ENROLLED | COMPLETED
    status = Column(String(20), default="ENROLLED", nullable=False)

    completed_at = Column(DateTime, nullable=True)

    # Unique constraint: one enrollment per user per course
    __table_args__ = (
        UniqueConstraint("user_id", "course_id", name="uq_user_course_enrollment"),
    )
