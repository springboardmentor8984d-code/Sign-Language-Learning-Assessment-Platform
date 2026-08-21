"""
test_certification.py
-------------------------
Sprint 8 / Phase 46, 48: certification eligibility, issuance,
uniqueness, verification, and revocation, at the service layer (fast,
reuses the same course/attempt fixtures pattern as
test_formal_assessment_engine.py).
"""

from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
import pytest

from app.content.course_service import ALPHABET_COURSE_ID
from app.database.models import PracticeSession, SessionStatus
from app.repositories.assessment_repository import AssessmentRepository
from app.repositories.progress_repository import ProgressRepository
from app.schemas.prediction import PredictionResponse
from app.services.certification_service import CertificationError, CertificationService
from app.services.formal_assessment_admin_service import FormalAssessmentAdminService
from app.services.formal_assessment_service import FormalAssessmentService

_TRAIN_CSV = Path(__file__).resolve().parents[2] / "reports" / "train.csv"


def _real_landmarks_for(sign: str) -> list[float]:
    df = pd.read_csv(_TRAIN_CSV)
    feature_cols = [c for c in df.columns if c != "label"]
    row = df[df["label"] == sign].iloc[0]
    return row[feature_cols].tolist()


def _make_learner_eligible(db_session, user_id: str) -> str:
    """
    Shared setup: an active assessment, a passing attempt, full course
    engagement, and a healthy practice history (so Sprint 6's SRS score
    clears the certification minimum). Returns the assessment_id.
    """
    admin = FormalAssessmentAdminService(db_session)
    definition = admin.create_definition(course_id=ALPHABET_COURSE_ID, title="Cert Test Exam", passing_score=70.0)
    admin.add_item(definition["id"], lesson_id=1)  # A
    admin.set_active(definition["id"], True)

    from app.content.course_service import CourseService
    course = CourseService(db_session).get_course(ALPHABET_COURSE_ID)
    prog_repo = ProgressRepository(db_session)
    for module in course.modules:
        for lesson in module.lessons:
            prog_repo.mark_viewed(user_id, lesson.id)

    assess_repo = AssessmentRepository(db_session)
    sess = PracticeSession(user_id=user_id, lesson_id=1, status=SessionStatus.completed)
    db_session.add(sess)
    db_session.flush()
    for _ in range(8):
        assess_repo.create(
            session_id=sess.id, user_id=user_id, lesson_id=1, expected_gesture="A", predicted_gesture="A",
            is_correct=True, confidence=0.95, stability_score=0.95, overall_score=0.9,
            gesture_quality_score=90.0, assessment_state="CORRECT", component_scores={}, detected_issues=[],
            model_version="v1", assessment_engine_version="v1",
        )
    db_session.commit()

    gesture_mock = MagicMock()
    formal_service = FormalAssessmentService(db_session, gesture_service=gesture_mock)
    started = formal_service.start_attempt(user_id, definition["id"])
    item = started["items"][0]
    gesture_mock.predict.return_value = PredictionResponse(
        gesture="A", confidence=0.95, processing_time=0.01, landmarks=_real_landmarks_for("A"), model_version="v1",
    )
    formal_service.submit_item(user_id, started["attempt_id"], item["assessment_item_id"], b"fake")
    formal_service.submit_attempt(user_id, started["attempt_id"])

    return definition["id"]


# ---------------------------------------------------------------------
# Phase 17: eligibility
# ---------------------------------------------------------------------

def test_ineligible_learner_with_no_history(db_session, learner_user):
    service = CertificationService(db_session)
    result = service.check_eligibility(learner_user["id"], ALPHABET_COURSE_ID)
    assert result["eligible"] is False
    assert result["requirements"]["course_completed"] is False
    assert result["requirements"]["assessment_passed"] is False
    assert len(result["missing"]) > 0


def test_eligible_learner_after_completing_everything(db_session, learner_user):
    _make_learner_eligible(db_session, learner_user["id"])
    service = CertificationService(db_session)
    result = service.check_eligibility(learner_user["id"], ALPHABET_COURSE_ID)
    assert result["eligible"] is True
    assert result["missing"] == []


# ---------------------------------------------------------------------
# Phase 21, 41, 46: issuance, idempotency, uniqueness
# ---------------------------------------------------------------------

def test_certificate_issuance_for_eligible_learner(db_session, learner_user):
    _make_learner_eligible(db_session, learner_user["id"])
    service = CertificationService(db_session)
    cert = service.issue_certificate(learner_user["id"], ALPHABET_COURSE_ID)
    assert cert["certificate_number"].startswith("SLP-")
    assert cert["status"] == "ACTIVE"


def test_issuance_rejected_for_ineligible_learner(db_session, learner_user):
    service = CertificationService(db_session)
    with pytest.raises(CertificationError, match="not yet eligible"):
        service.issue_certificate(learner_user["id"], ALPHABET_COURSE_ID)


def test_duplicate_issuance_request_returns_same_certificate(db_session, learner_user):
    _make_learner_eligible(db_session, learner_user["id"])
    service = CertificationService(db_session)
    first = service.issue_certificate(learner_user["id"], ALPHABET_COURSE_ID)
    second = service.issue_certificate(learner_user["id"], ALPHABET_COURSE_ID)
    third = service.issue_certificate(learner_user["id"], ALPHABET_COURSE_ID)
    assert first["id"] == second["id"] == third["id"]

    from app.repositories.certificate_repository import CertificateRepository
    all_certs = CertificateRepository(db_session).list_for_user(learner_user["id"])
    assert len(all_certs) == 1  # never five certificates from five clicks


def test_certificate_numbers_and_verification_codes_are_unique_across_learners(db_session, learner_user, other_learner_user):
    _make_learner_eligible(db_session, learner_user["id"])
    _make_learner_eligible(db_session, other_learner_user["id"])
    service = CertificationService(db_session)
    cert1 = service.issue_certificate(learner_user["id"], ALPHABET_COURSE_ID)
    cert2 = service.issue_certificate(other_learner_user["id"], ALPHABET_COURSE_ID)
    assert cert1["certificate_number"] != cert2["certificate_number"]

    from app.repositories.certificate_repository import CertificateRepository
    repo = CertificateRepository(db_session)
    c1 = repo.get(cert1["id"])
    c2 = repo.get(cert2["id"])
    assert c1.verification_code != c2.verification_code


def test_pdf_is_actually_generated_on_disk(db_session, learner_user):
    _make_learner_eligible(db_session, learner_user["id"])
    service = CertificationService(db_session)
    cert = service.issue_certificate(learner_user["id"], ALPHABET_COURSE_ID)

    from app.services.certificate_pdf import read_certificate_pdf
    pdf_bytes = read_certificate_pdf(cert["id"])
    assert pdf_bytes is not None
    assert pdf_bytes[:4] == b"%PDF"


# ---------------------------------------------------------------------
# Phase 27-29, 46: public verification
# ---------------------------------------------------------------------

def test_public_verification_of_valid_certificate(db_session, learner_user):
    _make_learner_eligible(db_session, learner_user["id"])
    service = CertificationService(db_session)
    cert = service.issue_certificate(learner_user["id"], ALPHABET_COURSE_ID)

    from app.repositories.certificate_repository import CertificateRepository
    raw = CertificateRepository(db_session).get(cert["id"])

    result = service.verify(raw.verification_code)
    assert result["valid"] is True
    assert result["status"] == "ACTIVE"
    assert result["certificate_number"] == cert["certificate_number"]
    # Safe-fields-only contract - never leak email or user id.
    assert "email" not in result
    assert "user_id" not in result


def test_invalid_verification_code_returns_safe_false(db_session):
    service = CertificationService(db_session)
    assert service.verify("this-code-does-not-exist") == {"valid": False}


def test_revoked_certificate_verification_shows_revoked_not_valid(db_session, learner_user, admin_user):
    _make_learner_eligible(db_session, learner_user["id"])
    service = CertificationService(db_session)
    cert = service.issue_certificate(learner_user["id"], ALPHABET_COURSE_ID)

    service.revoke(cert["id"], actor_user_id=admin_user["id"], reason="Testing revocation")

    from app.repositories.certificate_repository import CertificateRepository
    raw = CertificateRepository(db_session).get(cert["id"])
    result = service.verify(raw.verification_code)
    assert result["valid"] is False
    assert result["status"] == "REVOKED"


def test_revocation_requires_a_reason(db_session, learner_user, admin_user):
    _make_learner_eligible(db_session, learner_user["id"])
    service = CertificationService(db_session)
    cert = service.issue_certificate(learner_user["id"], ALPHABET_COURSE_ID)
    with pytest.raises(CertificationError, match="reason is required"):
        service.revoke(cert["id"], actor_user_id=admin_user["id"], reason="   ")


# ---------------------------------------------------------------------
# Phase 48: ownership
# ---------------------------------------------------------------------

def test_learner_cannot_access_another_learners_certificate(db_session, learner_user, other_learner_user):
    _make_learner_eligible(db_session, learner_user["id"])
    service = CertificationService(db_session)
    cert = service.issue_certificate(learner_user["id"], ALPHABET_COURSE_ID)

    with pytest.raises(CertificationError, match="not found"):
        service.get_owned(other_learner_user["id"], cert["id"])
