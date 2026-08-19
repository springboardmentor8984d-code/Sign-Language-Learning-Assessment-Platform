import enum
from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, JSON, Enum, Boolean
from sqlalchemy.orm import relationship
from app.database import Base

class AssessmentStatus(str, enum.Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    IN_PROGRESS = "IN_PROGRESS"

class Assessment(Base):
    __tablename__ = "assessments"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    level = Column(String(50), default="Beginner")
    description = Column(Text, nullable=True)
    passing_score = Column(Float, default=75.0)
    duration_minutes = Column(Integer, default=20)
    sign_ids = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)

    histories = relationship("AssessmentHistory", back_populates="assessment", cascade="all, delete-orphan")

class AssessmentHistory(Base):
    __tablename__ = "assessment_histories"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    assessment_id = Column(Integer, ForeignKey("assessments.id", ondelete="CASCADE"), nullable=False)
    overall_score = Column(Float, default=0.0)
    hand_shape_acc = Column(Float, default=0.0)
    motion_acc = Column(Float, default=0.0)
    timing_acc = Column(Float, default=0.0)
    position_acc = Column(Float, default=0.0)
    status = Column(Enum(AssessmentStatus), default=AssessmentStatus.IN_PROGRESS)
    notes = Column(Text, nullable=True)
    completed_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="assessment_history")
    assessment = relationship("Assessment", back_populates="histories")
    gesture_results = relationship("GestureResult", back_populates="history", cascade="all, delete-orphan")

class GestureResult(Base):
    __tablename__ = "gesture_results"

    id = Column(Integer, primary_key=True, index=True)
    assessment_history_id = Column(Integer, ForeignKey("assessment_histories.id", ondelete="CASCADE"), nullable=False)
    sign_id = Column(Integer, ForeignKey("signs.id", ondelete="CASCADE"), nullable=False)
    score = Column(Float, default=0.0)
    is_correct = Column(Boolean, default=False)
    mistake_details = Column(JSON, default=list)

    history = relationship("AssessmentHistory", back_populates="gesture_results")
