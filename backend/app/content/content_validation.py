"""
content_validation.py
------------------------
Sprint 2 / Phase 18: checks the BUILT course content (not the raw
data file) for internal consistency. Run once at content build time
in development (CourseService._build_alphabet_course calls this and
logs a warning if anything comes back - content problems shouldn't
crash the whole app) and by a dedicated test
(tests/test_content_validation.py, which asserts the list is empty).

Two entry points:
  - validate_course_content(course): structural checks using the
    Course/CourseModule tree (duplicate ids/slugs/order, module/course
    relationship integrity, missing sign).
  - validate_lessons(lessons): deeper per-lesson checks that need the
    full Lesson objects (missing difficulty, model_label mismatches,
    a dynamic sign incorrectly marked practice_enabled).
"""

from app.schemas.course import Course, Lesson, RecognitionMode


def validate_course_content(course: Course) -> list[str]:
    problems: list[str] = []

    seen_lesson_ids: set[int] = set()
    seen_module_ids: set[str] = set()

    for module in course.modules:
        if module.id in seen_module_ids:
            problems.append(f"Duplicate module id: {module.id!r}")
        seen_module_ids.add(module.id)

        if module.course_id != course.id:
            problems.append(f"Module {module.id!r} has course_id={module.course_id!r}, "
                             f"expected {course.id!r} (invalid course relationship)")

        seen_orders_in_module: set[int] = set()
        for lesson_summary in module.lessons:
            if lesson_summary.id in seen_lesson_ids:
                problems.append(f"Duplicate lesson id: {lesson_summary.id!r}")
            seen_lesson_ids.add(lesson_summary.id)

            if lesson_summary.module_id != module.id:
                problems.append(f"Lesson {lesson_summary.id!r} has module_id={lesson_summary.module_id!r}, "
                                 f"expected {module.id!r} (invalid module relationship)")

            if lesson_summary.order in seen_orders_in_module:
                problems.append(f"Duplicate lesson order {lesson_summary.order!r} within module {module.id!r}")
            seen_orders_in_module.add(lesson_summary.order)

            if not lesson_summary.sign or not lesson_summary.sign.strip():
                problems.append(f"Lesson {lesson_summary.id!r} is missing a sign")

    return problems


def validate_lessons(lessons: list[Lesson]) -> list[str]:
    """Deeper checks that need the full Lesson objects, plus cross-lesson duplicate-slug detection."""
    problems: list[str] = []
    seen_slugs: dict[str, int] = {}

    for lesson in lessons:
        if not lesson.slug or not lesson.slug.strip():
            problems.append(f"Lesson {lesson.id!r} is missing a slug")
        elif lesson.slug in seen_slugs:
            problems.append(f"Duplicate lesson slug {lesson.slug!r}: lessons {seen_slugs[lesson.slug]} and {lesson.id}")
        else:
            seen_slugs[lesson.slug] = lesson.id

        if lesson.recognition_mode == RecognitionMode.dynamic and lesson.practice_enabled:
            problems.append(
                f"Lesson {lesson.id!r} ({lesson.sign}) is recognition_mode='dynamic' but practice_enabled=True - "
                f"a per-frame classifier cannot genuinely assess a motion sign; this is a content contradiction."
            )

        if lesson.recognition_available and lesson.model_label is None:
            problems.append(f"Lesson {lesson.id!r} ({lesson.sign}) has recognition_available=True but no model_label.")

        if lesson.recognition_available and lesson.model_label != lesson.sign:
            problems.append(f"Lesson {lesson.id!r} ({lesson.sign}) has model_label={lesson.model_label!r}, "
                             f"which does not match its own sign - likely a mapping error.")

        if lesson.difficulty is None:
            problems.append(f"Lesson {lesson.id!r} ({lesson.sign}) is missing a difficulty.")

    return problems
