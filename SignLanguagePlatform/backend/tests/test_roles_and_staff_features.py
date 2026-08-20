import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
from app.models import assessment_entities, attempt, certificate, course_content, practice_session, trainer_note, user  # noqa: F401
from app.models.user import ROLE_ACCESSIBILITY_TRAINER, ROLE_ADMIN, ROLE_INSTRUCTOR, ROLE_LEARNER, User
from app.services.auth.auth_service import AuthService, InvalidRoleError
from app.services.course.course_content_service import (
    CourseContentService,
    CoursePermissionError,
)
from app.services.analytics.trainer_analytics_service import TrainerAnalyticsService, TrainerNoteService
from app.models.attempt import Attempt


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    yield session
    session.close()


def _make_user(db, email="u@example.com", role=ROLE_LEARNER):
    u = User(full_name="Test User", email=email, hashed_password="x", role=role)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


# --------------------------------------------------------------------- #
# Auth: role-based registration
# --------------------------------------------------------------------- #
def test_register_all_four_roles(db_session):
    service = AuthService()
    for i, role in enumerate([ROLE_LEARNER, ROLE_INSTRUCTOR, ROLE_ACCESSIBILITY_TRAINER, ROLE_ADMIN]):
        user_obj = service.register(db_session, f"User {i}", f"user{i}@example.com", "Passw0rd!", role=role)
        assert user_obj.role == role


def test_register_unknown_role_rejected(db_session):
    service = AuthService()
    with pytest.raises(InvalidRoleError):
        service.register(db_session, "Bad", "bad@example.com", "Passw0rd!", role="superuser")


def test_register_defaults_to_learner(db_session):
    service = AuthService()
    user_obj = service.register(db_session, "Default", "default@example.com", "Passw0rd!")
    assert user_obj.role == ROLE_LEARNER


# --------------------------------------------------------------------- #
# Course content service (Instructor)
# --------------------------------------------------------------------- #
def test_instructor_can_manage_own_course(db_session):
    instructor = _make_user(db_session, "inst@example.com", ROLE_INSTRUCTOR)
    service = CourseContentService()
    course = service.create_course(db_session, instructor.id, "ASL Basics", "Intro course")
    assert course.created_by == instructor.id

    lesson = service.add_lesson(db_session, course.id, instructor, "Letters A-E", "Content here", "A")
    assert lesson.course_id == course.id
    assert lesson.gesture_focus == "A"

    updated = service.update_course(db_session, course.id, instructor, status="published")
    assert updated.status == "published"


def test_instructor_cannot_manage_others_course(db_session):
    instructor1 = _make_user(db_session, "inst1@example.com", ROLE_INSTRUCTOR)
    instructor2 = _make_user(db_session, "inst2@example.com", ROLE_INSTRUCTOR)
    service = CourseContentService()
    course = service.create_course(db_session, instructor1.id, "Course A")

    with pytest.raises(CoursePermissionError):
        service.update_course(db_session, course.id, instructor2, title="Hijacked")

    with pytest.raises(CoursePermissionError):
        service.delete_course(db_session, course.id, instructor2)


def test_admin_can_manage_any_course(db_session):
    instructor = _make_user(db_session, "inst@example.com", ROLE_INSTRUCTOR)
    admin = _make_user(db_session, "admin@example.com", ROLE_ADMIN)
    service = CourseContentService()
    course = service.create_course(db_session, instructor.id, "Course A")

    # Admin bypasses ownership check entirely.
    updated = service.update_course(db_session, course.id, admin, title="Admin Edited")
    assert updated.title == "Admin Edited"


def test_delete_course_cascades_lessons(db_session):
    instructor = _make_user(db_session, "inst@example.com", ROLE_INSTRUCTOR)
    service = CourseContentService()
    course = service.create_course(db_session, instructor.id, "Course A")
    service.add_lesson(db_session, course.id, instructor, "Lesson 1")
    service.delete_course(db_session, course.id, instructor)

    from app.models.course_content import Lesson

    remaining = db_session.query(Lesson).filter(Lesson.course_id == course.id).all()
    assert remaining == []


# --------------------------------------------------------------------- #
# Trainer analytics + notes
# --------------------------------------------------------------------- #
def test_trainer_learner_profile_and_notes(db_session):
    learner = _make_user(db_session, "learner@example.com", ROLE_LEARNER)
    trainer = _make_user(db_session, "trainer@example.com", ROLE_ACCESSIBILITY_TRAINER)

    for i in range(5):
        db_session.add(
            Attempt(
                user_id=learner.id,
                expected_label="A",
                predicted_label="A" if i < 2 else "B",
                confidence=0.8,
                inference_time=0.01,
                is_correct=(i < 2),
            )
        )
    db_session.commit()

    analytics = TrainerAnalyticsService()
    profile = analytics.get_learner_profile(db_session, learner.id)
    assert profile["total_practice_attempts"] == 5
    assert profile["overall_accuracy"] == 40.0

    notes = TrainerNoteService()
    note = notes.add_note(db_session, learner.id, trainer, "Great improvement on B!")
    assert note.learner_id == learner.id
    assert note.author_name == trainer.full_name

    all_notes = notes.list_notes(db_session, learner.id)
    assert len(all_notes) == 1


def test_weak_skill_areas_aggregated_across_learners(db_session):
    learner1 = _make_user(db_session, "l1@example.com", ROLE_LEARNER)
    learner2 = _make_user(db_session, "l2@example.com", ROLE_LEARNER)

    for learner in (learner1, learner2):
        for i in range(4):
            db_session.add(
                Attempt(
                    user_id=learner.id,
                    expected_label="Z",
                    predicted_label="Y",
                    confidence=0.5,
                    inference_time=0.01,
                    is_correct=False,
                )
            )
    db_session.commit()

    analytics = TrainerAnalyticsService()
    weak_areas = analytics.get_weak_skill_areas(db_session)
    assert any(w["label"] == "Z" and w["accuracy"] == 0.0 for w in weak_areas)
