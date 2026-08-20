from datetime import datetime
from sqlalchemy import Column, Integer, Float, Boolean, String, DateTime, ForeignKey
from backend.app.database.base import Base


class AssessmentAnswer(Base):

    __tablename__ = "assessment_answers"

    answer_id = Column(Integer, primary_key=True, autoincrement=True)

    attempt_id = Column(Integer, ForeignKey("assessment_attempts.attempt_id"), nullable=False)

    question_id = Column(Integer, ForeignKey("assessment_questions.question_id"), nullable=False)

    expected_sign = Column(String(10), nullable=False)

    predicted_sign = Column(String(10), nullable=True)

    is_correct = Column(Boolean, default=False)

    confidence = Column(Float, default=0.0)

    inference_time_ms = Column(Float, default=0.0)

    created_at = Column(DateTime, default=datetime.utcnow)
