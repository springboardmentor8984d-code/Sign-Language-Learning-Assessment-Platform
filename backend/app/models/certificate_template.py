from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from backend.app.database.base import Base


class CertificateTemplate(Base):
    __tablename__ = "certificate_templates"

    template_id = Column(Integer, primary_key=True, autoincrement=True)

    # Optional association to a specific course (null means global default template)
    course_id = Column(Integer, ForeignKey("courses.course_id"), nullable=True, unique=True)

    # Header and Titles
    title = Column(String(200), default="Certificate of Completion", nullable=False)
    subtitle = Column(String(255), default="Sign Language Learning & Assessment Platform", nullable=False)
    statement_text = Column(String(255), default="This certificate is proudly presented to", nullable=False)

    # Level: BEGINNER | INTERMEDIATE | ADVANCED | PROFESSIONAL | DYNAMIC
    cert_level = Column(String(50), default="BEGINNER", nullable=False)

    # Visual Theme / Layout: CLASSIC_ACADEMIC | MODERN_DISTINCTION | ELEGANT_NAVY
    layout_style = Column(String(50), default="CLASSIC_ACADEMIC", nullable=False)

    # Signatories:
    # If trainer_name is null/empty, dynamically loaded from course instructor or assigned trainer
    trainer_name = Column(String(100), nullable=True)
    trainer_title = Column(String(100), default="Lead ASL Instructor / Trainer", nullable=False)

    # If admin_name is null/empty, dynamically loaded from platform Admin user in DB
    admin_name = Column(String(100), nullable=True)
    admin_title = Column(String(100), default="Platform Administrator", nullable=False)

    # Footer Branding & Verification Text
    footer_text = Column(
        String(255),
        default="SignLearn AI — Sign Language Learning & Assessment Platform",
        nullable=False
    )

    is_active = Column(Boolean, default=True, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
