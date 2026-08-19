from sqlalchemy import Column, Integer, String, Text, ForeignKey
from backend.app.database.base import Base


class CourseLesson(Base):

    __tablename__ = "course_lessons"

    lesson_id = Column(Integer, primary_key=True, autoincrement=True)

    module_id = Column(Integer, ForeignKey("course_modules.module_id"), nullable=False)

    title = Column(String(200), nullable=False)

    content = Column(Text, nullable=True)

    # Optional: links to the existing ASL alphabet sign letter
    sign_letter = Column(String(5), nullable=True)

    # Reference image URL or path
    image_url = Column(String(500), nullable=True)

    order_index = Column(Integer, default=0)
