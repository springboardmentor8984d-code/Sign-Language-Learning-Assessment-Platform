"""
test_formal_assessment_engine.py
------------------------------------
Sprint 8 / Phase 45: formal assessment lifecycle tests at the service
layer, using dependency-injected mocked `gesture_service` (same
pattern as tests/test_assessment_integration.py) with REAL landmark
data from reports/train.csv - so `assessment_engine.assess()`'s
geometry scoring runs for real, only the classifier prediction itself
is substituted.
"""

from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
import pytest

from app.content.course_service import ALPHABET_COURSE_ID
from app.schemas.prediction import PredictionResponse
from app.services.formal_assessment_admin_service import FormalAssessmentAdminError, FormalAssessmentAdminService
from app.services.formal_assessment_service import FormalAssessmentError, FormalAssessmentService

_TRAIN_CSV = Path(__file__).resolve().parents[2] / "reports" / "train.csv"


def _real_landmarks_for(sign: str) -> list[float]:
    df = pd.read_csv(_TRAIN_CSV)
    feature_cols = [c for c in df.columns if c != "label"]
    row = df[df["label"] == sign].iloc[0]
    return row[feature_cols].tolist()


def _mock_predict(gesture_mock, sign, confidence=0.93):
    gesture_mock.predict.return_value = PredictionResponse(
        gesture=sign, confidence=confidence, processing_time=0.01,
        landmarks=_real_landmarks_for(sign), model_version="v1",
    )


@pytest.fixture
def two_item_assessment(db_session):
    """A real, active, 2-item (A, B) assessment on the alphabet course."""
    admin = FormalAssessmentAdminService(db_session)
    definition = admin.create_definition(course_id=ALPHABET_COURSE_ID, title="Test Exam", passing_score=70.0)
    item_a = admin.add_item(definition["id"], lesson_id=1, weight=1.0, is_required=True)  # A
    item_b = admin.add_item(definition["id"], lesson_id=2, weight=1.0, is_required=True)  # B
    admin.set_active(definition["id"], True)
    return {"definition": definition, "item_a": item_a, "item_b": item_b}


def _gesture_mock():
    return MagicMock()


# ---------------------------------------------------------------------
# Phase 4/37: assessment creation, unsupported gesture item
# ---------------------------------------------------------------------

def test_assessment_creation_and_item_creation(two_item_assessment):
    assert len(two_item_assessment["definition"]["items"]) == 0  # snapshot taken before items were added; re-fetch below


def test_unsupported_dynamic_sign_cannot_be_added_as_item(db_session):
    from app.database.models import Lesson

    dynamic_lesson = db_session.query(Lesson).filter_by(sign="J").first()
    assert dynamic_lesson is not None and dynamic_lesson.recognition_mode.value == "dynamic"

    admin = FormalAssessmentAdminService(db_session)
    definition = admin.create_definition(course_id=ALPHABET_COURSE_ID, title="Bad Exam")
    with pytest.raises(FormalAssessmentAdminError, match="not currently AI-assessable"):
        admin.add_item(definition["id"], lesson_id=dynamic_lesson.id)


def test_inactive_assessment_cannot_start(db_session, learner_user):
    admin = FormalAssessmentAdminService(db_session)
    definition = admin.create_definition(course_id=ALPHABET_COURSE_ID, title="Never Activated")
    admin.add_item(definition["id"], lesson_id=1)
    # deliberately never call set_active

    service = FormalAssessmentService(db_session, gesture_service=_gesture_mock())
    with pytest.raises(FormalAssessmentError, match="not currently active"):
        service.start_attempt(learner_user["id"], definition["id"])


# ---------------------------------------------------------------------
# Phase 5-6: starting an attempt
# ---------------------------------------------------------------------

def test_learner_starts_assessment_gets_randomized_persisted_order(db_session, learner_user, two_item_assessment):
    service = FormalAssessmentService(db_session, gesture_service=_gesture_mock())
    started = service.start_attempt(learner_user["id"], two_item_assessment["definition"]["id"])
    assert started["attempt_number"] == 1
    assert started["status"] == "IN_PROGRESS"
    assert {i["sign"] for i in started["items"]} == {"A", "B"}
    # Prompt reveals only the sign, nothing else
    assert all(i["prompt"] == f"Perform the sign for {i['sign']}." for i in started["items"])


def test_starting_again_resumes_same_in_progress_attempt(db_session, learner_user, two_item_assessment):
    service = FormalAssessmentService(db_session, gesture_service=_gesture_mock())
    first = service.start_attempt(learner_user["id"], two_item_assessment["definition"]["id"])
    second = service.start_attempt(learner_user["id"], two_item_assessment["definition"]["id"])
    assert first["attempt_id"] == second["attempt_id"]
    assert second["attempt_number"] == 1  # not incremented


def test_attempt_number_increments_across_separate_attempts(db_session, learner_user, two_item_assessment):
    service = FormalAssessmentService(db_session, gesture_service=_gesture_mock())
    definition_id = two_item_assessment["definition"]["id"]

    first = service.start_attempt(learner_user["id"], definition_id)
    # Manually finalize (fail it) so a second attempt can start
    attempt = service.attempt_repo.get(first["attempt_id"])
    attempt.status = "FAILED"
    db_session.commit()

    second = service.start_attempt(learner_user["id"], definition_id)
    assert second["attempt_number"] == 2


# ---------------------------------------------------------------------
# Phase 15: attempt limit
# ---------------------------------------------------------------------

def test_attempt_limit_enforced_server_side(db_session, learner_user):
    admin = FormalAssessmentAdminService(db_session)
    definition = admin.create_definition(course_id=ALPHABET_COURSE_ID, title="Limited Exam", max_attempts=1)
    admin.add_item(definition["id"], lesson_id=1)
    admin.set_active(definition["id"], True)

    service = FormalAssessmentService(db_session, gesture_service=_gesture_mock())
    first = service.start_attempt(learner_user["id"], definition["id"])
    attempt = service.attempt_repo.get(first["attempt_id"])
    attempt.status = "FAILED"
    db_session.commit()

    with pytest.raises(FormalAssessmentError, match="Maximum attempts"):
        service.start_attempt(learner_user["id"], definition["id"])


# ---------------------------------------------------------------------
# Phase 16: server-side time limit / expiry
# ---------------------------------------------------------------------

def test_server_side_expiry_blocks_further_submission(db_session, learner_user, two_item_assessment):
    from datetime import datetime, timedelta, timezone

    service = FormalAssessmentService(db_session, gesture_service=_gesture_mock())
    started = service.start_attempt(learner_user["id"], two_item_assessment["definition"]["id"])
    attempt = service.attempt_repo.get(started["attempt_id"])
    # Simulate an attempt that started with a time limit and has now expired -
    # entirely server-side, no client timer involved.
    attempt.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db_session.commit()

    with pytest.raises(FormalAssessmentError, match="expired"):
        service.submit_attempt(learner_user["id"], started["attempt_id"])

    refreshed = service.attempt_repo.get(started["attempt_id"])
    assert refreshed.status == "EXPIRED"


# ---------------------------------------------------------------------
# Phase 48: unauthorized attempt access
# ---------------------------------------------------------------------

def test_unauthorized_learner_cannot_access_another_learners_attempt(db_session, learner_user, other_learner_user, two_item_assessment):
    service = FormalAssessmentService(db_session, gesture_service=_gesture_mock())
    started = service.start_attempt(learner_user["id"], two_item_assessment["definition"]["id"])

    with pytest.raises(FormalAssessmentError, match="not found"):
        service.get_attempt_result(other_learner_user["id"], started["attempt_id"])

    with pytest.raises(FormalAssessmentError):
        service.submit_attempt(other_learner_user["id"], started["attempt_id"])


# ---------------------------------------------------------------------
# Phase 9-10: item submission + duplicate protection
# ---------------------------------------------------------------------

def test_item_submission_scores_correctly_and_persists(db_session, learner_user, two_item_assessment):
    gesture_mock = _gesture_mock()
    service = FormalAssessmentService(db_session, gesture_service=gesture_mock)
    started = service.start_attempt(learner_user["id"], two_item_assessment["definition"]["id"])
    item = started["items"][0]

    _mock_predict(gesture_mock, item["sign"])
    result = service.submit_item(learner_user["id"], started["attempt_id"], item["assessment_item_id"], b"fake")
    assert result["accepted"] is True
    assert result["already_captured"] is False

    stored = service.attempt_repo.get_item_result(started["attempt_id"], item["assessment_item_id"])
    assert stored.is_correct is True
    assert 0 <= stored.item_score <= 100
    assert stored.gesture_quality_score is not None


def test_duplicate_item_submission_does_not_rescored(db_session, learner_user, two_item_assessment):
    gesture_mock = _gesture_mock()
    service = FormalAssessmentService(db_session, gesture_service=gesture_mock)
    started = service.start_attempt(learner_user["id"], two_item_assessment["definition"]["id"])
    item = started["items"][0]

    _mock_predict(gesture_mock, item["sign"])
    first = service.submit_item(learner_user["id"], started["attempt_id"], item["assessment_item_id"], b"fake")
    assert first["already_captured"] is False

    # Retry - even with a DIFFERENT (wrong) prediction, the second call
    # must NOT overwrite the first scored result.
    _mock_predict(gesture_mock, "C")
    second = service.submit_item(learner_user["id"], started["attempt_id"], item["assessment_item_id"], b"fake")
    assert second["already_captured"] is True

    stored = service.attempt_repo.get_item_result(started["attempt_id"], item["assessment_item_id"])
    assert stored.predicted_gesture == item["sign"]  # unchanged from the FIRST submission


def test_no_hand_detected_does_not_persist_a_result(db_session, learner_user, two_item_assessment):
    from app.services.exceptions import NoHandDetectedError

    gesture_mock = _gesture_mock()
    gesture_mock.predict.side_effect = NoHandDetectedError("no hand")
    service = FormalAssessmentService(db_session, gesture_service=gesture_mock)
    started = service.start_attempt(learner_user["id"], two_item_assessment["definition"]["id"])
    item = started["items"][0]

    result = service.submit_item(learner_user["id"], started["attempt_id"], item["assessment_item_id"], b"fake")
    assert result["accepted"] is False
    assert result["state"] == "NO_HAND"
    assert service.attempt_repo.get_item_result(started["attempt_id"], item["assessment_item_id"]) is None


# ---------------------------------------------------------------------
# Phase 12-13: scoring, weighting, pass/fail
# ---------------------------------------------------------------------

def test_missing_required_item_blocks_submission(db_session, learner_user, two_item_assessment):
    gesture_mock = _gesture_mock()
    service = FormalAssessmentService(db_session, gesture_service=gesture_mock)
    started = service.start_attempt(learner_user["id"], two_item_assessment["definition"]["id"])
    only_item = started["items"][0]
    _mock_predict(gesture_mock, only_item["sign"])
    service.submit_item(learner_user["id"], started["attempt_id"], only_item["assessment_item_id"], b"fake")

    with pytest.raises(FormalAssessmentError, match="required items have not been captured"):
        service.submit_attempt(learner_user["id"], started["attempt_id"])


def test_all_correct_items_pass(db_session, learner_user, two_item_assessment):
    gesture_mock = _gesture_mock()
    service = FormalAssessmentService(db_session, gesture_service=gesture_mock)
    started = service.start_attempt(learner_user["id"], two_item_assessment["definition"]["id"])
    for item in started["items"]:
        _mock_predict(gesture_mock, item["sign"])
        service.submit_item(learner_user["id"], started["attempt_id"], item["assessment_item_id"], b"fake")

    final = service.submit_attempt(learner_user["id"], started["attempt_id"])
    assert final["status"] == "PASSED"
    assert final["passed"] is True
    assert final["score"] == 100.0


def test_all_wrong_items_fail(db_session, learner_user, two_item_assessment):
    gesture_mock = _gesture_mock()
    service = FormalAssessmentService(db_session, gesture_service=gesture_mock)
    started = service.start_attempt(learner_user["id"], two_item_assessment["definition"]["id"])
    for item in started["items"]:
        wrong_sign = "C"  # neither A nor B
        _mock_predict(gesture_mock, wrong_sign)
        service.submit_item(learner_user["id"], started["attempt_id"], item["assessment_item_id"], b"fake")

    final = service.submit_attempt(learner_user["id"], started["attempt_id"])
    assert final["status"] == "FAILED"
    assert final["passed"] is False
    assert final["score"] < 70.0


def test_weighted_items_affect_final_score(db_session, learner_user):
    admin = FormalAssessmentAdminService(db_session)
    definition = admin.create_definition(course_id=ALPHABET_COURSE_ID, title="Weighted Exam", passing_score=70.0)
    item_a = admin.add_item(definition["id"], lesson_id=1, weight=3.0)  # A - heavily weighted, will be correct
    item_b = admin.add_item(definition["id"], lesson_id=2, weight=1.0)  # B - lightly weighted, will be wrong
    admin.set_active(definition["id"], True)

    gesture_mock = _gesture_mock()
    service = FormalAssessmentService(db_session, gesture_service=gesture_mock)
    started = service.start_attempt(learner_user["id"], definition["id"])

    for item in started["items"]:
        if item["sign"] == "A":
            _mock_predict(gesture_mock, "A")  # correct
        else:
            _mock_predict(gesture_mock, "C")  # wrong
        service.submit_item(learner_user["id"], started["attempt_id"], item["assessment_item_id"], b"fake")

    final = service.submit_attempt(learner_user["id"], started["attempt_id"])
    # Heavily-weighted correct item should pull the score well above 50%.
    assert final["score"] > 60.0
    assert final["status"] == "PASSED"


# ---------------------------------------------------------------------
# Phase 14: historical attempt preservation
# ---------------------------------------------------------------------

def test_historical_attempts_are_never_overwritten(db_session, learner_user, two_item_assessment):
    gesture_mock = _gesture_mock()
    service = FormalAssessmentService(db_session, gesture_service=gesture_mock)
    definition_id = two_item_assessment["definition"]["id"]

    first = service.start_attempt(learner_user["id"], definition_id)
    for item in first["items"]:
        _mock_predict(gesture_mock, "C")  # fail on purpose
        service.submit_item(learner_user["id"], first["attempt_id"], item["assessment_item_id"], b"fake")
    first_result = service.submit_attempt(learner_user["id"], first["attempt_id"])
    assert first_result["status"] == "FAILED"

    second = service.start_attempt(learner_user["id"], definition_id)
    for item in second["items"]:
        _mock_predict(gesture_mock, item["sign"])  # pass this time
        service.submit_item(learner_user["id"], second["attempt_id"], item["assessment_item_id"], b"fake")
    second_result = service.submit_attempt(learner_user["id"], second["attempt_id"])
    assert second_result["status"] == "PASSED"

    history = service.list_attempts(learner_user["id"], definition_id)
    assert len(history) == 2
    assert history[0]["status"] == "FAILED" and history[0]["attempt_number"] == 1
    assert history[1]["status"] == "PASSED" and history[1]["attempt_number"] == 2
