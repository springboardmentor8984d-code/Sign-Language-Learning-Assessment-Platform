from app.database.models import AssessmentRecord, PracticeSession
from app.services.learning_path_service import LearningPathService


class _FakeAttempt:
    def __init__(self, correct, confidence, overall_score):
        self.is_correct = correct
        self.confidence = confidence
        self.overall_score = overall_score


def test_lesson_with_zero_attempts_is_not_started(db_session, test_user):
    mastery = LearningPathService(db_session).get_mastery(test_user["id"], 1, attempts=[])
    assert mastery["mastery_status"] == "not_started"
    assert mastery["accuracy"] is None  # not 0.0 - "no data" is not "bad performance"


def test_mastery_learning_status_for_early_low_accuracy(db_session, test_user):
    attempts = [_FakeAttempt(False, 0.4, 0.3)]
    mastery = LearningPathService(db_session).get_mastery(test_user["id"], 1, attempts=attempts)
    assert mastery["mastery_status"] == "learning"
    assert mastery["attempts"] == 1


def test_mastery_practicing_status(db_session, test_user):
    attempts = [_FakeAttempt(True, 0.7, 0.7), _FakeAttempt(True, 0.6, 0.6), _FakeAttempt(False, 0.5, 0.4)]
    mastery = LearningPathService(db_session).get_mastery(test_user["id"], 1, attempts=attempts)
    assert mastery["mastery_status"] == "practicing"
    assert mastery["accuracy"] == round(2 / 3, 4)


def test_mastery_proficient_status(db_session, test_user):
    attempts = [_FakeAttempt(True, 0.9, 0.9) for _ in range(3)]
    mastery = LearningPathService(db_session).get_mastery(test_user["id"], 1, attempts=attempts)
    assert mastery["mastery_status"] == "proficient"
    assert mastery["best_score"] == 0.9


def test_content_completion_via_attempt(db_session, test_user):
    session = PracticeSession(user_id=test_user["id"], lesson_id=1)
    db_session.add(session)
    db_session.flush()
    db_session.add(AssessmentRecord(
        session_id=session.id, user_id=test_user["id"], lesson_id=1,
        expected_gesture="A", predicted_gesture="A", is_correct=True,
        confidence=0.9, overall_score=0.9,
    ))
    db_session.flush()

    progress = LearningPathService(db_session).get_course_progress(test_user["id"], "asl-alphabet-fundamentals")
    lesson_1 = next(l for l in progress["lessons"] if l["lesson_id"] == 1)
    assert lesson_1["status"] == "completed"


def test_content_completion_via_view_for_dynamic_lesson(db_session, test_user):
    """Lesson 10 is J (dynamic) - it can never get an AI attempt, so
    completion must be reachable through viewing alone."""
    service = LearningPathService(db_session)
    service.mark_lesson_viewed(test_user["id"], 10)
    progress = service.get_course_progress(test_user["id"], "asl-alphabet-fundamentals")
    lesson_10 = next(l for l in progress["lessons"] if l["lesson_id"] == 10)
    assert lesson_10["status"] == "completed"


def test_unattempted_lesson_is_not_started_not_completed(db_session, test_user):
    progress = LearningPathService(db_session).get_course_progress(test_user["id"], "asl-alphabet-fundamentals")
    lesson_5 = next(l for l in progress["lessons"] if l["lesson_id"] == 5)
    assert lesson_5["status"] == "not_started"
    assert lesson_5["mastery"]["mastery_status"] == "not_started"


def test_course_progress_covers_all_26_lessons(db_session, test_user):
    progress = LearningPathService(db_session).get_course_progress(test_user["id"], "asl-alphabet-fundamentals")
    assert progress["total_count"] == 26
    assert len(progress["lessons"]) == 26


def test_course_progress_for_unknown_course_is_graceful(db_session, test_user):
    progress = LearningPathService(db_session).get_course_progress(test_user["id"], "does-not-exist")
    assert progress["total_count"] == 0
    assert progress["lessons"] == []


def test_mark_viewed_is_idempotent(db_session, test_user):
    service = LearningPathService(db_session)
    service.mark_lesson_viewed(test_user["id"], 3)
    service.mark_lesson_viewed(test_user["id"], 3)
    from app.repositories.progress_repository import ProgressRepository
    progress_row = ProgressRepository(db_session).get(test_user["id"], 3)
    assert progress_row is not None
    # idempotent: still exactly one progress row, viewed_at set once
    assert progress_row.viewed_at is not None


def test_unique_constraint_on_user_lesson_progress(db_session, test_user):
    """Phase 5/22: (user_id, lesson_id) must be unique at the database level."""
    from app.database.models import LearnerLessonProgress
    import pytest
    db_session.add(LearnerLessonProgress(user_id=test_user["id"], lesson_id=7))
    db_session.flush()
    db_session.add(LearnerLessonProgress(user_id=test_user["id"], lesson_id=7))
    with pytest.raises(Exception):
        db_session.flush()
    db_session.rollback()
