from datetime import datetime
from sqlalchemy import Column, Integer, Float, DateTime, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from app.database import Base

class PracticeSession(Base):
    __tablename__ = "practice_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    sign_id = Column(Integer, ForeignKey("signs.id", ondelete="SET NULL"), nullable=True)
    duration_seconds = Column(Integer, default=60)
    average_accuracy = Column(Float, default=0.0)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="practice_sessions")
    attempts = relationship("PracticeAttempt", back_populates="session", cascade="all, delete-orphan")

class PracticeAttempt(Base):
    __tablename__ = "practice_attempts"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("practice_sessions.id", ondelete="SET NULL"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    sign_id = Column(Integer, ForeignKey("signs.id", ondelete="CASCADE"), nullable=False)
    hand_shape_score = Column(Float, default=0.0)
    motion_score = Column(Float, default=0.0)
    timing_score = Column(Float, default=0.0)
    position_score = Column(Float, default=0.0)
    overall_score = Column(Float, default=0.0)
    feedback_text = Column(Text, nullable=True)
    error_types = Column(JSON, default=list)  # ["INCORRECT_HAND_SHAPE", "INCORRECT_POSITION"]
    captured_landmarks = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="practice_attempts")
    sign = relationship("Sign", back_populates="practice_attempts")
    session = relationship("PracticeSession", back_populates="attempts")
