from datetime import datetime
from sqlalchemy import Column, Integer, Float, Boolean, String, DateTime, ForeignKey
from backend.app.database.base import Base


class AssessmentAttempt(Base):

    __tablename__ = "assessment_attempts"

    attempt_id = Column(Integer, primary_key=True, autoincrement=True)

    assessment_id = Column(Integer, ForeignKey("course_assessments.assessment_id"), nullable=False)

    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)

    course_id = Column(Integer, ForeignKey("courses.course_id"), nullable=False)

    started_at = Column(DateTime, default=datetime.utcnow)

    completed_at = Column(DateTime, nullable=True)

    total_questions = Column(Integer, default=0)

    correct_answers = Column(Integer, default=0)

    score_percentage = Column(Float, default=0.0)

    passed = Column(Boolean, default=False)

    # IN_PROGRESS | COMPLETED | ABANDONED
    status = Column(String(20), default="IN_PROGRESS")
