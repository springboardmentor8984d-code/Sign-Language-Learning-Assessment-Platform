import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
from app.models import assessment_entities, attempt, certificate, practice_session, user  # noqa: F401
from app.models.user import User
from app.services.assessment.admin_assessment_service import (
    AdminAssessmentService,
    InvalidAssessmentConfigError,
)
from app.services.assessment.learner_assessment_service import (
    AssessmentAccessError,
    AssessmentStateError,
    LearnerAssessmentService,
)


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    yield session
    session.close()


def _make_user(db, email="u@example.com"):
    u = User(full_name="Test User", email=email, hashed_password="x")
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def test_create_practice_assessment_rejects_unsupported_gesture(db_session):
    admin = _make_user(db_session, "admin@example.com")
    service = AdminAssessmentService()
    with pytest.raises(InvalidAssessmentConfigError):
        service.create_practice_assessment(
            db_session, created_by=admin.id, title="Bad", description="", gestures=["A", "1"]
        )


def test_practice_assessment_full_lifecycle_pass(db_session):
    admin = _make_user(db_session, "admin@example.com")
    learner = _make_user(db_session, "learner@example.com")

    admin_service = AdminAssessmentService()
    learner_service = LearnerAssessmentService()

    assessment = admin_service.create_practice_assessment(
        db_session, created_by=admin.id, title="Beginner", description="", gestures=["A", "B", "C"], passing_score=70
    )
    admin_service.publish(db_session, assessment.id)

    attempt = learner_service.start_attempt(db_session, learner.id, assessment.id)
    assert attempt.total_questions == 3

    answered = 0
    while True:
        q = learner_service.get_next_question(db_session, learner.id, attempt.id)
        if q is None:
            break
        assert "image_label" not in q  # practice type must never expose the image
        learner_service.submit_practice_answer(
            db_session, learner.id, attempt.id, q["question_id"], predicted_label=q["target_letter"]
        )
        answered += 1
    assert answered == 3

    result = learner_service.complete_attempt(db_session, learner.id, attempt.id)
    assert result["passed"] is True
    assert result["score"] == 100.0
    assert result["certificate_id"] is not None


def test_picture_assessment_options_include_correct_answer(db_session):
    admin = _make_user(db_session, "admin@example.com")
    admin_service = AdminAssessmentService()
    assessment = admin_service.create_picture_assessment(
        db_session,
        created_by=admin.id,
        title="Picture Quiz",
        description="",
        questions=[{"image_label": "A", "options": ["B", "C"]}],  # correct answer missing from options
    )
    question = assessment.questions[0]
    assert "A" in question.options_list()


def test_cannot_answer_same_question_twice(db_session):
    admin = _make_user(db_session, "admin@example.com")
    learner = _make_user(db_session, "learner@example.com")
    admin_service = AdminAssessmentService()
    learner_service = LearnerAssessmentService()

    assessment = admin_service.create_practice_assessment(
        db_session, created_by=admin.id, title="T", description="", gestures=["A"], passing_score=70
    )
    admin_service.publish(db_session, assessment.id)
    attempt = learner_service.start_attempt(db_session, learner.id, assessment.id)
    q = learner_service.get_next_question(db_session, learner.id, attempt.id)
    learner_service.submit_practice_answer(db_session, learner.id, attempt.id, q["question_id"], "A")

    with pytest.raises(AssessmentStateError):
        learner_service.submit_practice_answer(db_session, learner.id, attempt.id, q["question_id"], "A")


def test_learner_cannot_access_other_learners_attempt(db_session):
    admin = _make_user(db_session, "admin@example.com")
    learner1 = _make_user(db_session, "l1@example.com")
    learner2 = _make_user(db_session, "l2@example.com")
    admin_service = AdminAssessmentService()
    learner_service = LearnerAssessmentService()

    assessment = admin_service.create_practice_assessment(
        db_session, created_by=admin.id, title="T", description="", gestures=["A"], passing_score=70
    )
    admin_service.publish(db_session, assessment.id)
    attempt = learner_service.start_attempt(db_session, learner1.id, assessment.id)

    with pytest.raises(AssessmentAccessError):
        learner_service.get_next_question(db_session, learner2.id, attempt.id)


def test_fail_case_produces_no_certificate(db_session):
    admin = _make_user(db_session, "admin@example.com")
    learner = _make_user(db_session, "learner@example.com")
    admin_service = AdminAssessmentService()
    learner_service = LearnerAssessmentService()

    assessment = admin_service.create_practice_assessment(
        db_session, created_by=admin.id, title="T", description="", gestures=["A", "B"], passing_score=90
    )
    admin_service.publish(db_session, assessment.id)
    attempt = learner_service.start_attempt(db_session, learner.id, assessment.id)

    while True:
        q = learner_service.get_next_question(db_session, learner.id, attempt.id)
        if q is None:
            break
        learner_service.submit_practice_answer(db_session, learner.id, attempt.id, q["question_id"], "Z")  # wrong

    result = learner_service.complete_attempt(db_session, learner.id, attempt.id)
    assert result["passed"] is False
    assert result["certificate_id"] is None


def test_self_assessment_randomizes_from_full_alphabet(db_session):
    learner = _make_user(db_session)
    learner_service = LearnerAssessmentService()
    assessment = learner_service.create_self_assessment(db_session, question_count=10, passing_score=75)
    assert assessment.question_count == 10
    assert assessment.is_self_assessment is True
    gestures = [q.gesture for q in assessment.questions]
    assert len(set(gestures)) == 10  # no repeats
