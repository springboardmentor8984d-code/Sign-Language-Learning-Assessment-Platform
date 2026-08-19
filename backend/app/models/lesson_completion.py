from datetime import datetime
from sqlalchemy import Column, Integer, DateTime, ForeignKey, UniqueConstraint
from backend.app.database.base import Base


class LessonCompletion(Base):

    __tablename__ = "lesson_completions"

    completion_id = Column(Integer, primary_key=True, autoincrement=True)

    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)

    course_lesson_id = Column(Integer, ForeignKey("course_lessons.lesson_id"), nullable=False)

    completed_at = Column(DateTime, default=datetime.utcnow)

    # Prevent duplicate completions
    __table_args__ = (
        UniqueConstraint("user_id", "course_lesson_id", name="uq_user_lesson_completion"),
    )
