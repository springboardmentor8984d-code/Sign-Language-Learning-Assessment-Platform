"""
course_service.py
--------------------
Sprint 3: reads course/module/lesson content from PostgreSQL via
CourseRepository, instead of Sprint 2's in-memory build from
alphabet_content.py. alphabet_content.py is now only read by
scripts/seed_courses.py - this service never touches it directly.

Takes a `db: Session` per call (like every other Sprint 3 service) -
the old get_shared_course_service() singleton is gone, since a shared
in-memory build made sense for content built once at import time, but
not for a per-request database session. See app/content/lesson_service.py
for the thin backward-compatible adapter that keeps
`from app.content.lesson_service import LessonService` working for
any code that hasn't been updated to take a `db` parameter directly.

Converts ORM rows to the same Pydantic schemas (app/schemas/course.py)
the API already returns, so response shapes are unchanged from Sprint 2.
"""

from sqlalchemy.orm import Session

from app.content.recognition_support import is_recognition_available
from app.database.models import Course as CourseModel
from app.database.models import CourseModule as CourseModuleModel
from app.database.models import Lesson as LessonModel
from app.repositories.course_repository import CourseRepository
from app.schemas.course import (
    Course, CourseModule, CourseSummary, Lesson, LessonSummary,
    MediaReference, PracticeCapability, RecognitionMode,
)

ALPHABET_COURSE_ID = "asl-alphabet-fundamentals"


class CourseService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = CourseRepository(db)

    # ---------------------------------------------------------------- #
    # Public read API - same method names/shapes as Sprint 2
    # ---------------------------------------------------------------- #

    def get_courses(self) -> list[CourseSummary]:
        courses = self.repo.list_courses()
        summaries = []
        for c in courses:
            lesson_count = sum(len(m.lessons) for m in c.modules) if c.id == ALPHABET_COURSE_ID else 0
            summaries.append(CourseSummary(
                id=c.id, slug=c.slug, title=c.title, description=c.description,
                category=c.category, difficulty=c.difficulty, is_active=c.is_active,
                lesson_count=lesson_count,
            ))
        return summaries

    def get_course(self, course_id: str) -> Course | None:
        c = self.repo.get_course(course_id)
        return None if c is None else _course_to_schema(c)

    def get_modules(self, course_id: str) -> list[CourseModule] | None:
        c = self.repo.get_course(course_id)
        if c is None:
            return None
        return [_module_to_schema(m) for m in c.modules]

    def get_lessons_for_module(self, module_id: str) -> list[LessonSummary] | None:
        module = self.repo.get_module(module_id)
        if module is None:
            return None
        return [_to_summary(l) for l in module.lessons]

    def get_all_lessons(self, difficulty: str | None = None, recognition_mode: str | None = None) -> list[LessonSummary]:
        lessons = self.repo.list_lessons(difficulty=difficulty, recognition_mode=recognition_mode)
        return [_to_summary(l) for l in lessons]

    def get_lesson(self, lesson_id: int) -> Lesson | None:
        l = self.repo.get_lesson(lesson_id)
        return None if l is None else _lesson_to_schema(l)

    def get_next_lesson(self, lesson_id: int) -> Lesson | None:
        l = self.repo.get_next_lesson(lesson_id)
        return None if l is None else _lesson_to_schema(l)

    def get_next_supported_lesson(self, lesson_id: int) -> Lesson | None:
        l = self.repo.get_next_supported_lesson(lesson_id)
        return None if l is None else _lesson_to_schema(l)

    def get_practice_capability(self, lesson_id: int) -> PracticeCapability:
        """Phase 9 (unchanged logic from Sprint 2): the single source of truth
        for 'can practice start for this lesson right now', now reading the
        stored (seed-time) recognition_available snapshot from the database."""
        lesson = self.repo.get_lesson(lesson_id)
        if lesson is None:
            return PracticeCapability(practice_available=False, reason="LESSON_NOT_FOUND",
                                       message=f"Lesson {lesson_id} does not exist.", lesson_id=lesson_id)
        if lesson.recognition_mode == RecognitionMode.dynamic:
            return PracticeCapability(
                practice_available=False, reason="DYNAMIC_RECOGNITION_NOT_AVAILABLE",
                message="This sign requires motion-based recognition, which is not available in the "
                        "current model. You can still learn the hand-shape and motion below.",
                lesson_id=lesson_id,
            )
        if not lesson.practice_enabled:
            return PracticeCapability(practice_available=False, reason="PRACTICE_NOT_ENABLED",
                                       message="This lesson does not offer AI practice.", lesson_id=lesson_id)
        if not lesson.recognition_available:
            return PracticeCapability(
                practice_available=False, reason="MODEL_DOES_NOT_SUPPORT_LABEL",
                message="The current AI model does not recognize this sign yet.", lesson_id=lesson_id,
            )
        return PracticeCapability(practice_available=True, lesson_id=lesson_id)


def _to_summary(l: LessonModel) -> LessonSummary:
    return LessonSummary(
        id=l.id, sign=l.sign, title=l.title, difficulty=l.difficulty,
        recognition_mode=l.recognition_mode.value, recognition_available=l.recognition_available,
        module_id=l.module_id, order=l.display_order,
    )


def _lesson_to_schema(l: LessonModel) -> Lesson:
    return Lesson(
        id=l.id, module_id=l.module_id, slug=l.slug, sign=l.sign, title=l.title,
        description=l.description, meaning=l.meaning, instructions=l.instructions,
        difficulty=l.difficulty, content_type=l.content_type,
        media=MediaReference(media_available=l.media_available, image_url=l.image_url, video_url=l.video_url),
        recognition_mode=l.recognition_mode.value, recognition_available=l.recognition_available,
        model_label=l.model_label, practice_enabled=l.practice_enabled, order=l.display_order,
        learning_objectives=l.learning_objectives, expected_fingers=l.expected_fingers,
    )


def _module_to_schema(m: CourseModuleModel) -> CourseModule:
    return CourseModule(
        id=m.id, course_id=m.course_id, title=m.title, description=m.description,
        order=m.display_order, lessons=[_to_summary(l) for l in m.lessons],
    )


def _course_to_schema(c: CourseModel) -> Course:
    return Course(
        id=c.id, slug=c.slug, title=c.title, description=c.description, category=c.category,
        difficulty=c.difficulty, estimated_duration=c.estimated_duration, language=c.language,
        is_active=c.is_active, modules=[_module_to_schema(m) for m in c.modules],
        learning_objectives=c.learning_objectives,
    )
