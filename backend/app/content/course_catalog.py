"""
course_catalog.py
--------------------
Sprint 2 / Phase 3: valid catalog entries for the 5 SRS categories
that don't have real course content this sprint. These are NOT fake
lessons - each is an empty, clearly `is_active=False` placeholder so
the category exists as real architecture (GET /courses lists it,
GET /courses/{id} returns a real Course with zero modules) without
pretending there's content behind it.

Only "Beginner Sign Language" (the ASL Alphabet Fundamentals course,
built in course_service.py) has real lessons this sprint.
"""

from app.schemas.course import Course, CourseCategory, CourseSummary, Difficulty

_PLACEHOLDER_COURSES = {
    "asl-intermediate-vocabulary": Course(
        id="asl-intermediate-vocabulary", slug="asl-intermediate-vocabulary",
        title="Intermediate Sign Language", description="Coming in a future sprint.",
        category=CourseCategory.intermediate_sign_language, difficulty=Difficulty.intermediate,
        estimated_duration="TBD", is_active=False, modules=[],
    ),
    "asl-advanced-vocabulary": Course(
        id="asl-advanced-vocabulary", slug="asl-advanced-vocabulary",
        title="Advanced Sign Language", description="Coming in a future sprint.",
        category=CourseCategory.advanced_sign_language, difficulty=Difficulty.advanced,
        estimated_duration="TBD", is_active=False, modules=[],
    ),
    "asl-everyday-communication": Course(
        id="asl-everyday-communication", slug="asl-everyday-communication",
        title="Everyday Communication", description="Coming in a future sprint.",
        category=CourseCategory.everyday_communication, difficulty=Difficulty.beginner,
        estimated_duration="TBD", is_active=False, modules=[],
    ),
    "asl-educational-vocabulary": Course(
        id="asl-educational-vocabulary", slug="asl-educational-vocabulary",
        title="Educational Vocabulary", description="Coming in a future sprint.",
        category=CourseCategory.educational_vocabulary, difficulty=Difficulty.intermediate,
        estimated_duration="TBD", is_active=False, modules=[],
    ),
    "asl-professional-communication": Course(
        id="asl-professional-communication", slug="asl-professional-communication",
        title="Professional Communication", description="Coming in a future sprint.",
        category=CourseCategory.professional_communication, difficulty=Difficulty.advanced,
        estimated_duration="TBD", is_active=False, modules=[],
    ),
}

EMPTY_CATEGORY_SUMMARIES = [
    CourseSummary(id=c.id, slug=c.slug, title=c.title, description=c.description,
                  category=c.category, difficulty=c.difficulty, is_active=c.is_active, lesson_count=0)
    for c in _PLACEHOLDER_COURSES.values()
]


def get_placeholder_course(course_id: str) -> Course | None:
    return _PLACEHOLDER_COURSES.get(course_id)
