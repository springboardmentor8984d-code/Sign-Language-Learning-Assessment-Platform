from app.content.course_service import CourseService
from app.content.recognition_support import get_supported_labels, is_recognition_available


def test_j_and_z_are_dynamic_mode(db_session):
    course_service = CourseService(db_session)
    j = course_service.get_lesson(10)
    z = course_service.get_lesson(26)
    assert j.sign == "J" and j.recognition_mode == "dynamic"
    assert z.sign == "Z" and z.recognition_mode == "dynamic"


def test_j_and_z_are_never_recognition_available(db_session):
    """Even if a future model happened to include 'J'/'Z' in its classes_,
    a per-frame classifier cannot genuinely assess a motion sign."""
    course_service = CourseService(db_session)
    j = course_service.get_lesson(10)
    z = course_service.get_lesson(26)
    assert j.recognition_available is False
    assert z.recognition_available is False
    assert j.practice_enabled is False
    assert z.practice_enabled is False


def test_all_other_letters_are_static_mode(db_session):
    course_service = CourseService(db_session)
    for lesson_id in range(1, 27):
        lesson = course_service.get_lesson(lesson_id)
        if lesson.sign not in ("J", "Z"):
            assert lesson.recognition_mode == "static"
            assert lesson.practice_enabled is True


def test_recognition_available_matches_real_model_classes(db_session):
    """recognition_available must come from the ACTUAL model's classes_,
    not an assumption - this test cross-checks against the real loaded model."""
    course_service = CourseService(db_session)
    supported_labels = get_supported_labels()
    for lesson_id in range(1, 27):
        lesson = course_service.get_lesson(lesson_id)
        if lesson.recognition_mode == "static":
            expected = lesson.sign in supported_labels
            assert lesson.recognition_available == expected, (
                f"Lesson {lesson.sign}: recognition_available={lesson.recognition_available} "
                f"but model classes_ {'includes' if expected else 'excludes'} it"
            )


def test_model_label_set_only_when_recognition_available(db_session):
    course_service = CourseService(db_session)
    for lesson_id in range(1, 27):
        lesson = course_service.get_lesson(lesson_id)
        if lesson.recognition_available:
            assert lesson.model_label == lesson.sign
        else:
            assert lesson.model_label is None


def test_is_recognition_available_helper_rejects_dynamic_regardless_of_model():
    # Even asking about a label that happens to be in the model's classes_
    # (e.g. "A"), dynamic mode must always resolve to unavailable.
    assert is_recognition_available("A", "dynamic") is False
