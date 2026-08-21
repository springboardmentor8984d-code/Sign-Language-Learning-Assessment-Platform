"""
lesson_service.py
--------------------
Thin backward-compatible adapter over CourseService, kept so any code
still calling LessonService().get_all_lessons()/get_lesson_by_id()
(the exact two methods it exposed since Sprint 2) doesn't need to
change. Sprint 3: both now take a `db: Session`, since content is
read from PostgreSQL - the one required change everywhere this is
constructed.
"""

from sqlalchemy.orm import Session

from app.content.course_service import CourseService
from app.schemas.course import Lesson, LessonSummary


class LessonService:
    def __init__(self, db: Session):
        self.course_service = CourseService(db)

    def get_all_lessons(self) -> list[LessonSummary]:
        return self.course_service.get_all_lessons()

    def get_lesson_by_id(self, lesson_id: int) -> Lesson | None:
        return self.course_service.get_lesson(lesson_id)
