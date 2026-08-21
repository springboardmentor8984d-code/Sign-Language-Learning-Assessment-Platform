import pytest
from sqlalchemy.exc import IntegrityError

from app.database.models import AssessmentRecord, Course, Lesson, PracticeSession
from app.repositories.assessment_repository import AssessmentRepository
from app.repositories.course_repository import CourseRepository
from app.repositories.practice_repository import PracticeRepository


def test_seed_idempotency_via_upserts(db_session):
    """Phase 14: re-running the exact upserts the seed script does must
    not create duplicate rows - matches scripts/seed_courses.py's own
    idempotent design, exercised directly here against the repository."""
    repo = CourseRepository(db_session)
    before = db_session.query(Lesson).count()

    # Re-upsert an existing lesson (id=1, "A") with the same data - twice.
    for _ in range(2):
        repo.upsert_lesson(
            1, module_id="asl-alpha-m1", slug="asl-letter-a", sign="A", title="Letter A",
            description="d", meaning="m", instructions=[], difficulty="Beginner",
            content_type="fingerspelling_letter", recognition_mode="static", recognition_available=True,
            model_label="A", practice_enabled=True, display_order=1, is_active=True,
            learning_objectives=[], expected_fingers={}, media_available=False,
        )
    db_session.flush()

    after = db_session.query(Lesson).count()
    assert after == before  # no duplicates


def test_practice_session_creation(db_session, test_user):
    repo = PracticeRepository(db_session)
    session = repo.create_session(user_id=test_user["id"], lesson_id=1, course_id="asl-alphabet-fundamentals")
    db_session.flush()
    assert session.id is not None
    assert session.status.value == "active"
    assert repo.count_attempts(session.id) == 0  # derived, never a stored counter


def test_assessment_record_creation(db_session, test_user):
    practice_repo = PracticeRepository(db_session)
    session = practice_repo.create_session(user_id=test_user["id"], lesson_id=1, course_id=None)

    assessment_repo = AssessmentRepository(db_session)
    record = assessment_repo.create(
        session_id=session.id, user_id=test_user["id"], lesson_id=1,
        expected_gesture="A", predicted_gesture="A", is_correct=True, confidence=0.9,
    )
    db_session.flush()
    assert record.id is not None
    assert practice_repo.count_attempts(session.id) == 1


def test_foreign_key_restrict_prevents_deleting_a_lesson_with_history(db_session, test_user):
    """Phase 7: historical assessment records must survive content
    changes - deleting a Lesson that has AssessmentRecords must fail,
    not silently cascade-delete the history."""
    practice_repo = PracticeRepository(db_session)
    session = practice_repo.create_session(user_id=test_user["id"], lesson_id=1, course_id=None)
    AssessmentRepository(db_session).create(
        session_id=session.id, user_id=test_user["id"], lesson_id=1,
        expected_gesture="A", predicted_gesture="A", is_correct=True,
    )
    db_session.flush()

    lesson = db_session.get(Lesson, 1)
    db_session.delete(lesson)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_deleting_a_user_cascades_to_their_own_data(db_session):
    """Phase 7: a user's OWN sessions/records/progress delete with their
    account (unlike lesson/course content, which never cascades)."""
    from app.repositories.user_repository import UserRepository
    user = UserRepository(db_session).create(email="cascade-test@example.com", name="X", password_hash="x")
    db_session.flush()
    session = PracticeRepository(db_session).create_session(user_id=user.id, lesson_id=2, course_id=None)
    db_session.flush()

    db_session.delete(user)
    db_session.flush()
    assert db_session.get(PracticeSession, session.id) is None


def test_assessment_history_pagination(db_session, test_user):
    practice_repo = PracticeRepository(db_session)
    assessment_repo = AssessmentRepository(db_session)
    session = practice_repo.create_session(user_id=test_user["id"], lesson_id=1, course_id=None)
    for i in range(5):
        assessment_repo.create(
            session_id=session.id, user_id=test_user["id"], lesson_id=1,
            expected_gesture="A", predicted_gesture="A", is_correct=True,
        )
    db_session.flush()

    page_1 = assessment_repo.list_for_user(test_user["id"], limit=2, offset=0)
    page_2 = assessment_repo.list_for_user(test_user["id"], limit=2, offset=2)
    assert len(page_1) == 2
    assert len(page_2) == 2
    assert {r.id for r in page_1}.isdisjoint({r.id for r in page_2})
    assert assessment_repo.count_for_user(test_user["id"]) == 5


def test_transaction_rollback_leaves_nothing_half_written(db_session, test_user):
    """
    Phase 12: force a failure between the AssessmentRecord insert and
    the commit, and confirm the whole transaction rolled back - no
    AssessmentRecord left behind despite the insert having succeeded
    at the database level before the failure.
    """
    practice_repo = PracticeRepository(db_session)
    session = practice_repo.create_session(user_id=test_user["id"], lesson_id=1, course_id=None)
    db_session.commit()

    assessment_repo = AssessmentRepository(db_session)
    try:
        assessment_repo.create(
            session_id=session.id, user_id=test_user["id"], lesson_id=1,
            expected_gesture="A", predicted_gesture="A", is_correct=True,
        )
        raise RuntimeError("simulated failure before commit")
    except RuntimeError:
        db_session.rollback()

    # A fresh query on the same session sees nothing - the insert was rolled back.
    remaining = assessment_repo.list_for_user(test_user["id"])
    assert remaining == []


def test_database_readiness_endpoint_reports_connected(client):
    r = client.get("/ready")
    assert r.status_code == 200
    body = r.json()
    assert body["database"] == "connected"
    assert body["status"] == "ready"
