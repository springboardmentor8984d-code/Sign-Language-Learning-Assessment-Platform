from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Float, Boolean, DateTime, ForeignKey, JSON
from backend.app.database.base import Base


class Course(Base):

    __tablename__ = "courses"

    course_id = Column(Integer, primary_key=True, autoincrement=True)

    title = Column(String(200), nullable=False)

    description = Column(Text, nullable=True)

    instructor_id = Column(Integer, ForeignKey("users.user_id"), nullable=True)

    difficulty = Column(
        String(20),
        default="BEGINNER",
        nullable=False
    )

    duration_hours = Column(Float, default=0.0)

    is_published = Column(Boolean, default=False)

    # Passing score percentage (e.g. 70.0 for 70%)
    passing_score = Column(Float, default=70.0)

    # JSON: {"BEGINNER": 0, "INTERMEDIATE": 70, "ADVANCED": 85, "PROFESSIONAL": 95}
    cert_level_thresholds = Column(JSON, nullable=True)

    thumbnail_url = Column(String(500), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
