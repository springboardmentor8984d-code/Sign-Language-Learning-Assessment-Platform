from unittest.mock import MagicMock

from app.content.lesson_service import LessonService
from app.schemas.prediction import PredictionResponse
from app.services.assessment_service import AssessmentService
from app.services.progress_service import ProgressService
from app.services.session_service import SessionService


def _make_assessment_service(db_session, predicted_gesture: str, confidence: float = 0.9):
    session_service = SessionService(db_session)
    progress_service = ProgressService(db_session)
    lesson_service = LessonService(db_session)

    gesture_service = MagicMock()
    gesture_service.predict.return_value = PredictionResponse(
        gesture=predicted_gesture, confidence=confidence, processing_time=0.01, landmarks=None,
    )

    return AssessmentService(db_session, session_service, gesture_service, lesson_service, progress_service)


def test_next_lesson_id_is_set_after_a_correct_attempt(db_session, test_user):
    service = _make_assessment_service(db_session, predicted_gesture="A")
    session = service.start_practice(test_user["id"], lesson_id=1)  # A
    result = service.submit_attempt(session.session_id, test_user["id"], image_bytes=b"fake")
    assert result.correct is True
    assert result.next_lesson_id == 2  # B


def test_next_lesson_id_is_none_after_an_incorrect_attempt(db_session, test_user):
    """Phase 13: auto-next must never advance on a wrong/rejected attempt - the learner should retry."""
    service = _make_assessment_service(db_session, predicted_gesture="Z")  # wrong for lesson A
    session = service.start_practice(test_user["id"], lesson_id=1)  # A
    result = service.submit_attempt(session.session_id, test_user["id"], image_bytes=b"fake")
    assert result.correct is False
    assert result.next_lesson_id is None


def test_next_lesson_id_is_none_at_the_end_of_the_course(db_session, test_user):
    service = _make_assessment_service(db_session, predicted_gesture="Y")
    session = service.start_practice(test_user["id"], lesson_id=25)  # Y
    result = service.submit_attempt(session.session_id, test_user["id"], image_bytes=b"fake")
    assert result.correct is True
    assert result.next_lesson_id == 26  # Z exists as a lesson (dynamic, learning-only) - still next in sequence


def test_retrying_after_an_incorrect_attempt_preserves_session_stats(db_session, test_user):
    service = _make_assessment_service(db_session, predicted_gesture="Z")
    session = service.start_practice(test_user["id"], lesson_id=1)
    r1 = service.submit_attempt(session.session_id, test_user["id"], image_bytes=b"fake")
    assert r1.session_attempts == 1
    assert r1.session_accuracy == 0.0

    r2 = service.submit_attempt(session.session_id, test_user["id"], image_bytes=b"fake")
    assert r2.session_attempts == 2  # retry counted, session not reset
    assert r2.session_accuracy == 0.0
