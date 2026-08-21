"""
course_repository.py
-----------------------
Sprint 3 / Phase 10 & 18: course/module/lesson data access.

`get_course()` and `list_courses()` use `selectinload` (Phase 18) to
eager-load modules -> lessons in a fixed small number of queries
instead of one query per module/lesson (the classic N+1 pattern this
phase explicitly calls out).

The `upsert_*` methods are only ever called from `scripts/seed_courses.py`
- idempotent by design (match on primary key, update-in-place if found,
insert if not), which is what makes running the seed script twice safe
(Phase 14: "running it twice must NOT create duplicate A-Z lessons").
"""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database.models import Course, CourseModule, Lesson


class CourseRepository:
    def __init__(self, db: Session):
        self.db = db

    # ---------------------------------------------------------------- #
    # Reads
    # ---------------------------------------------------------------- #

    def list_courses(self) -> list[Course]:
        return list(self.db.execute(select(Course).order_by(Course.title)).scalars().all())

    def get_course(self, course_id: str) -> Course | None:
        stmt = (
            select(Course)
            .where(Course.id == course_id)
            .options(selectinload(Course.modules).selectinload(CourseModule.lessons))
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_modules(self, course_id: str) -> list[CourseModule] | None:
        course = self.get_course(course_id)
        return None if course is None else course.modules

    def get_module(self, module_id: str) -> CourseModule | None:
        stmt = select(CourseModule).where(CourseModule.id == module_id).options(selectinload(CourseModule.lessons))
        return self.db.execute(stmt).scalar_one_or_none()

    def list_lessons(self, difficulty: str | None = None, recognition_mode: str | None = None) -> list[Lesson]:
        stmt = select(Lesson).where(Lesson.is_active.is_(True)).order_by(Lesson.display_order)
        if difficulty:
            stmt = stmt.where(Lesson.difficulty.ilike(difficulty))
        if recognition_mode:
            stmt = stmt.where(Lesson.recognition_mode == recognition_mode)
        return list(self.db.execute(stmt).scalars().all())

    def get_lesson(self, lesson_id: int) -> Lesson | None:
        return self.db.get(Lesson, lesson_id)

    def get_next_lesson(self, lesson_id: int) -> Lesson | None:
        current = self.get_lesson(lesson_id)
        if current is None:
            return None
        course_id = self.db.get(CourseModule, current.module_id).course_id
        stmt = (
            select(Lesson)
            .join(CourseModule, Lesson.module_id == CourseModule.id)
            .where(CourseModule.course_id == course_id)
            .where(Lesson.display_order > current.display_order)
            .order_by(Lesson.display_order)
            .limit(1)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_next_supported_lesson(self, lesson_id: int) -> Lesson | None:
        current = self.get_lesson(lesson_id)
        if current is None:
            return None
        course_id = self.db.get(CourseModule, current.module_id).course_id
        stmt = (
            select(Lesson)
            .join(CourseModule, Lesson.module_id == CourseModule.id)
            .where(CourseModule.course_id == course_id)
            .where(Lesson.display_order > current.display_order)
            .where(Lesson.recognition_available.is_(True))
            .order_by(Lesson.display_order)
            .limit(1)
        )
        return self.db.execute(stmt).scalar_one_or_none()

    # ---------------------------------------------------------------- #
    # Writes - seed script only (Phase 14/15)
    # ---------------------------------------------------------------- #

    def upsert_course(self, course_id: str, **fields) -> Course:
        course = self.db.get(Course, course_id)
        if course is None:
            course = Course(id=course_id, **fields)
            self.db.add(course)
        else:
            for key, value in fields.items():
                setattr(course, key, value)
        self.db.flush()
        return course

    def upsert_module(self, module_id: str, **fields) -> CourseModule:
        module = self.db.get(CourseModule, module_id)
        if module is None:
            module = CourseModule(id=module_id, **fields)
            self.db.add(module)
        else:
            for key, value in fields.items():
                setattr(module, key, value)
        self.db.flush()
        return module

    def upsert_lesson(self, lesson_id: int, **fields) -> Lesson:
        lesson = self.db.get(Lesson, lesson_id)
        if lesson is None:
            lesson = Lesson(id=lesson_id, **fields)
            self.db.add(lesson)
        else:
            for key, value in fields.items():
                setattr(lesson, key, value)
        self.db.flush()
        return lesson
