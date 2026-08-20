from sqlalchemy import Column, Integer, String, Text, ForeignKey
from backend.app.database.base import Base


class CourseModule(Base):

    __tablename__ = "course_modules"

    module_id = Column(Integer, primary_key=True, autoincrement=True)

    course_id = Column(Integer, ForeignKey("courses.course_id"), nullable=False)

    title = Column(String(200), nullable=False)

    description = Column(Text, nullable=True)

    order_index = Column(Integer, default=0)
