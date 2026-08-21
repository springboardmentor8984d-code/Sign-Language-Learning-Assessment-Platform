from app.content.content_validation import validate_course_content, validate_lessons
from app.content.course_service import CourseService


def test_real_content_has_no_validation_problems(db_session):
    course_service = CourseService(db_session)
    course = course_service.get_course("asl-alphabet-fundamentals")
    lessons = [course_service.get_lesson(i) for i in range(1, 27)]
    assert validate_course_content(course) == []
    assert validate_lessons(lessons) == []


def test_validation_catches_duplicate_module_id():
    from app.schemas.course import Course, CourseModule, Difficulty
    course = Course(
        id="c1", slug="c1", title="T", description="D", category="Beginner Sign Language",
        difficulty=Difficulty.beginner, estimated_duration="1h",
        modules=[
            CourseModule(id="m1", course_id="c1", title="M1", description="", order=1, lessons=[]),
            CourseModule(id="m1", course_id="c1", title="M1 dup", description="", order=2, lessons=[]),
        ],
    )
    problems = validate_course_content(course)
    assert any("Duplicate module id" in p for p in problems)


def test_validation_catches_dynamic_sign_with_practice_enabled():
    from app.schemas.course import Lesson, Difficulty, RecognitionMode
    bad_lesson = Lesson(
        id=1, module_id="m1", slug="bad", sign="J", title="J", description="d", meaning="m",
        difficulty=Difficulty.beginner, recognition_mode=RecognitionMode.dynamic,
        recognition_available=False, practice_enabled=True,  # contradiction
        order=1,
    )
    problems = validate_lessons([bad_lesson])
    assert any("contradiction" in p for p in problems)


def test_validation_catches_duplicate_slug():
    from app.schemas.course import Lesson, Difficulty, RecognitionMode
    lessons = [
        Lesson(id=1, module_id="m1", slug="dup", sign="A", title="A", description="d", meaning="m",
               difficulty=Difficulty.beginner, recognition_mode=RecognitionMode.static,
               recognition_available=False, practice_enabled=True, order=1),
        Lesson(id=2, module_id="m1", slug="dup", sign="B", title="B", description="d", meaning="m",
               difficulty=Difficulty.beginner, recognition_mode=RecognitionMode.static,
               recognition_available=False, practice_enabled=True, order=2),
    ]
    problems = validate_lessons(lessons)
    assert any("Duplicate lesson slug" in p for p in problems)
