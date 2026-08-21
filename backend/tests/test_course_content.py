from app.content.course_service import CourseService


def test_all_26_letters_exist_as_lessons(db_session):
    lessons = CourseService(db_session).get_all_lessons()
    assert len(lessons) == 26
    signs = {l.sign for l in lessons}
    assert signs == set("ABCDEFGHIJKLMNOPQRSTUVWXYZ")


def test_lesson_ids_are_unique(db_session):
    lessons = CourseService(db_session).get_all_lessons()
    ids = [l.id for l in lessons]
    assert len(ids) == len(set(ids))


def test_lesson_slugs_are_unique(db_session):
    course_service = CourseService(db_session)
    lessons = [course_service.get_lesson(i) for i in range(1, 27)]
    slugs = [l.slug for l in lessons]
    assert len(slugs) == len(set(slugs))


def test_course_retrieval(db_session):
    course = CourseService(db_session).get_course("asl-alphabet-fundamentals")
    assert course is not None
    assert course.title == "ASL Alphabet Fundamentals"
    assert course.is_active is True


def test_unknown_course_returns_none(db_session):
    assert CourseService(db_session).get_course("does-not-exist") is None


def test_module_retrieval(db_session):
    modules = CourseService(db_session).get_modules("asl-alphabet-fundamentals")
    assert modules is not None
    assert len(modules) == 4
    assert [m.id for m in modules] == ["asl-alpha-m1", "asl-alpha-m2", "asl-alpha-m3", "asl-alpha-m4"]


def test_every_lesson_belongs_to_exactly_one_module(db_session):
    course_service = CourseService(db_session)
    all_module_lesson_ids = []
    for module in course_service.get_modules("asl-alphabet-fundamentals"):
        all_module_lesson_ids.extend(l.id for l in module.lessons)
    assert sorted(all_module_lesson_ids) == list(range(1, 27))


def test_lesson_module_relationship_is_consistent(db_session):
    course_service = CourseService(db_session)
    for lesson_id in range(1, 27):
        lesson = course_service.get_lesson(lesson_id)
        module_lessons = course_service.get_lessons_for_module(lesson.module_id)
        assert any(l.id == lesson.id for l in module_lessons)


def test_lesson_retrieval_by_id(db_session):
    course_service = CourseService(db_session)
    lesson = course_service.get_lesson(1)
    assert lesson.sign == "A"
    lesson = course_service.get_lesson(26)
    assert lesson.sign == "Z"


def test_invalid_lesson_id_returns_none(db_session):
    assert CourseService(db_session).get_lesson(9999) is None


def test_placeholder_categories_exist_but_are_inactive(db_session):
    courses = CourseService(db_session).get_courses()
    ids = {c.id for c in courses}
    assert "asl-intermediate-vocabulary" in ids
    assert "asl-advanced-vocabulary" in ids
    assert "asl-everyday-communication" in ids
    assert "asl-educational-vocabulary" in ids
    assert "asl-professional-communication" in ids
    for c in courses:
        if c.id != "asl-alphabet-fundamentals":
            assert c.is_active is False
            assert c.lesson_count == 0


def test_lessons_have_no_broken_media_paths(db_session):
    """No reference assets exist in this repo yet - every lesson must
    honestly report media_available=False rather than a fake path."""
    course_service = CourseService(db_session)
    for lesson_id in range(1, 27):
        lesson = course_service.get_lesson(lesson_id)
        assert lesson.media.media_available is False
        assert lesson.media.image_url is None
        assert lesson.media.video_url is None
