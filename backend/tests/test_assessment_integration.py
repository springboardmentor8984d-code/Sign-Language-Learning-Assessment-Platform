from unittest.mock import MagicMock

import pandas as pd
from pathlib import Path

from app.content.lesson_service import LessonService
from app.database.models import AssessmentRecord
from app.schemas.prediction import PredictionResponse
from app.services.assessment_service import AssessmentService
from app.services.progress_service import ProgressService
from app.services.session_service import SessionService

_TRAIN_CSV = Path(__file__).resolve().parents[2] / "reports" / "train.csv"


def _real_landmarks_for(sign: str) -> list[float]:
    df = pd.read_csv(_TRAIN_CSV)
    feature_cols = [c for c in df.columns if c != "label"]
    row = df[df["label"] == sign].iloc[0]
    return row[feature_cols].tolist()


def _make_assessment_service(db_session, predicted_gesture, confidence=0.9, landmarks=None):
    session_service = SessionService(db_session)
    progress_service = ProgressService(db_session)
    lesson_service = LessonService(db_session)

    gesture_service = MagicMock()
    gesture_service.predict.return_value = PredictionResponse(
        gesture=predicted_gesture, confidence=confidence, processing_time=0.01,
        landmarks=landmarks, model_version="v1",
    )
    return AssessmentService(db_session, session_service, gesture_service, lesson_service, progress_service)


def test_stable_correct_sign_persists_full_assessment_record(db_session, test_user):
    landmarks = _real_landmarks_for("A")
    service = _make_assessment_service(db_session, "A", confidence=0.95, landmarks=landmarks)
    session = service.start_practice(test_user["id"], lesson_id=1)  # A
    result = service.submit_attempt(session.session_id, test_user["id"], image_bytes=b"fake")

    assert result.correct is True
    assert result.assessment_state in ("CORRECT", "CORRECT_BUT_IMPROVABLE")
    assert result.gesture_quality_score is not None
    assert result.classification_confidence == 0.95

    record = db_session.query(AssessmentRecord).filter_by(session_id=session.session_id).one()
    assert record.gesture_quality_score is not None
    assert record.assessment_state == result.assessment_state
    assert record.model_version == "v1"
    assert record.reference_profile_version is not None
    assert record.assessment_engine_version is not None
    assert record.component_scores is not None
    assert isinstance(record.detected_issues, list)


def test_stable_wrong_sign(db_session, test_user):
    landmarks = _real_landmarks_for("A")
    service = _make_assessment_service(db_session, "B", confidence=0.9, landmarks=landmarks)
    session = service.start_practice(test_user["id"], lesson_id=1)  # expected A
    result = service.submit_attempt(session.session_id, test_user["id"], image_bytes=b"fake")

    assert result.correct is False
    assert result.assessment_state == "WRONG_GESTURE"
    assert "B" in result.primary_feedback


def test_low_confidence_attempt(db_session, test_user):
    landmarks = _real_landmarks_for("A")
    service = _make_assessment_service(db_session, "A", confidence=0.2, landmarks=landmarks)
    session = service.start_practice(test_user["id"], lesson_id=1)
    result = service.submit_attempt(session.session_id, test_user["id"], image_bytes=b"fake")

    assert result.assessment_state == "LOW_CONFIDENCE"


def test_unsupported_dynamic_sign_never_reaches_assessment(client, test_user):
    """Phase 25: J/Z must be rejected at the capability layer before any
    assessment attempt is possible - never scored by static geometry."""
    from app.services.auth_dependency import get_current_user
    from app.main import app
    app.dependency_overrides[get_current_user] = lambda: test_user
    try:
        r = client.post("/practice/start", params={"lesson_id": 10})  # J
        assert r.status_code == 200
        body = r.json()
        assert body["practice_available"] is False
        assert body["reason"] == "DYNAMIC_RECOGNITION_NOT_AVAILABLE"
    finally:
        app.dependency_overrides.clear()


def test_assessment_persistence_survives_a_fresh_query(db_session, test_user):
    """Confirms the Sprint 5 columns are genuinely queryable afterward,
    not just present on the in-memory object right after the insert."""
    landmarks = _real_landmarks_for("A")
    service = _make_assessment_service(db_session, "A", confidence=0.95, landmarks=landmarks)
    session = service.start_practice(test_user["id"], lesson_id=1)
    service.submit_attempt(session.session_id, test_user["id"], image_bytes=b"fake")

    db_session.expire_all()  # force a real re-fetch from the database, not the session's identity map
    record = db_session.query(AssessmentRecord).filter_by(session_id=session.session_id).one()
    assert record.gesture_quality_score is not None
    assert record.primary_feedback is not None
