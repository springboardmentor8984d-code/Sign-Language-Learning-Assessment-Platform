from datetime import datetime
from sqlalchemy import Column, Integer, Float, String, Text, DateTime, ForeignKey
from backend.app.database.base import Base


class Certificate(Base):

    __tablename__ = "certificates"

    certificate_id = Column(Integer, primary_key=True, autoincrement=True)

    # Human-readable cert ID like SLAI-2026-000123 or SL-2026-A1B2C3
    cert_code = Column(String(50), unique=True, nullable=False)

    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)

    course_id = Column(Integer, ForeignKey("courses.course_id"), nullable=False)

    assessment_attempt_id = Column(Integer, ForeignKey("assessment_attempts.attempt_id"), nullable=True)

    template_id = Column(Integer, ForeignKey("certificate_templates.template_id"), nullable=True)

    # Snapshot of learner name at time of issue
    full_name = Column(String(100), nullable=False)

    # Snapshot of course name and description at time of issue
    course_name = Column(String(200), nullable=False)
    course_description = Column(Text, nullable=True)

    score_percentage = Column(Float, default=0.0)
    completion_percentage = Column(Float, default=100.0)

    # BEGINNER | INTERMEDIATE | ADVANCED | PROFESSIONAL
    cert_level = Column(String(30), default="BEGINNER")

    # COURSE_COMPLETION | SKILL_ASSESSMENT
    cert_type = Column(String(50), default="COURSE_COMPLETION")

    # Snapshot of signatories at time of issue
    trainer_name = Column(String(100), nullable=True)
    admin_name = Column(String(100), nullable=True)

    issued_at = Column(DateTime, default=datetime.utcnow)
