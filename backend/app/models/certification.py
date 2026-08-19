import enum
from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text, Enum, Boolean, JSON
from sqlalchemy.orm import relationship
from app.database import Base

class CertificationLevel(str, enum.Enum):
    BEGINNER = "Beginner"
    INTERMEDIATE = "Intermediate"
    ADVANCED = "Advanced"
    PROFESSIONAL = "Professional"

class CertificationStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    PENDING_EVALUATION = "PENDING_EVALUATION"
    EXPIRED = "EXPIRED"

class Certification(Base):
    __tablename__ = "certifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    level = Column(Enum(CertificationLevel), nullable=False)
    certificate_number = Column(String(100), unique=True, index=True, nullable=False)
    final_score = Column(Float, default=0.0)
    status = Column(Enum(CertificationStatus), default=CertificationStatus.ACTIVE)
    issue_date = Column(DateTime, default=datetime.utcnow)
    expiry_date = Column(DateTime, nullable=True)
    verified_by = Column(String(255), default="SLLAP AI Board")
    verification_hash = Column(String(255), nullable=False)

    user = relationship("User", back_populates="certifications")

class NotificationType(str, enum.Enum):
    PRACTICE_REMINDER = "PRACTICE_REMINDER"
    ASSESSMENT_ALERT = "ASSESSMENT_ALERT"
    COURSE_COMPLETION = "COURSE_COMPLETION"
    ACHIEVEMENT = "ACHIEVEMENT"
    ANNOUNCEMENT = "ANNOUNCEMENT"

class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    type = Column(Enum(NotificationType), default=NotificationType.PRACTICE_REMINDER)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="notifications")

class Achievement(Base):
    __tablename__ = "achievements"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    badge_icon = Column(String(100), default="Award")
    unlocked_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="achievements")

class Recommendation(Base):
    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    reason = Column(Text, nullable=False)
    target_type = Column(String(50), default="SIGN")  # SIGN, LESSON, MODULE
    target_id = Column(Integer, nullable=True)
    priority = Column(Integer, default=1)
    is_completed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="recommendations")

class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    report_type = Column(String(50), nullable=False) # LEARNING, ASSESSMENT, ACCURACY, CERTIFICATION, PROGRESS
    format = Column(String(20), default="PDF") # PDF, EXCEL
    generated_by = Column(String(255), default="System")
    file_path = Column(String(500), nullable=True)
    summary_data = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
