from sqlalchemy import Column, Integer, String, Text, Float, Boolean, ForeignKey
from backend.app.database.base import Base


class CourseAssessment(Base):

    __tablename__ = "course_assessments"

    assessment_id = Column(Integer, primary_key=True, autoincrement=True)

    course_id = Column(Integer, ForeignKey("courses.course_id"), nullable=False)

    title = Column(String(200), nullable=False)

    description = Column(Text, nullable=True)

    # Number of sign questions
    total_questions = Column(Integer, default=10)

    # Percentage required to pass (e.g. 70.0)
    passing_score = Column(Float, default=70.0)

    # How many attempts allowed (0 = unlimited)
    max_attempts = Column(Integer, default=3)

    # Time limit in minutes (0 = no limit)
    time_limit_minutes = Column(Integer, default=0)

    # Soft delete / archival flag to safely preserve historical attempts
    is_active = Column(Boolean, default=True, nullable=False)
