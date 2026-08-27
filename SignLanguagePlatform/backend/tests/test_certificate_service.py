import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
from app.models import assessment_entities, attempt, certificate, practice_session, user  # noqa: F401
from app.models.assessment_entities import Assessment, AssessmentAttempt
from app.models.user import User
from app.services.certificates.certificate_service import CertificateService


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    yield session
    session.close()


def _setup_attempt(db, passed: bool, score: float = 80.0):
    u = User(full_name="Learner", email=f"l{passed}{score}@example.com", hashed_password="x")
    db.add(u)
    db.commit()
    db.refresh(u)

    a = Assessment(title="Test Assessment", type="practice", passing_score=75.0, question_count=5)
    db.add(a)
    db.commit()
    db.refresh(a)

    att = AssessmentAttempt(
        user_id=u.id,
        assessment_id=a.id,
        total_questions=5,
        correct_answers=4 if passed else 1,
        incorrect_answers=1 if passed else 4,
        score=score,
        passed=passed,
        passing_score_snapshot=75.0,
    )
    db.add(att)
    db.commit()
    db.refresh(att)
    return u, a, att


def test_certificate_issued_on_pass(db_session):
    u, a, att = _setup_attempt(db_session, passed=True, score=92.0)
    service = CertificateService()
    cert = service.issue_if_passed(db_session, att)
    assert cert is not None
    assert cert.user_id == u.id
    assert cert.score == 92.0
    assert cert.certificate_number.startswith("CERT-")


def test_no_certificate_on_fail(db_session):
    u, a, att = _setup_attempt(db_session, passed=False, score=40.0)
    service = CertificateService()
    cert = service.issue_if_passed(db_session, att)
    assert cert is None


def test_certificate_issuance_is_idempotent(db_session):
    u, a, att = _setup_attempt(db_session, passed=True, score=80.0)
    service = CertificateService()
    cert1 = service.issue_if_passed(db_session, att)
    cert2 = service.issue_if_passed(db_session, att)
    assert cert1.id == cert2.id

    all_certs = service.list_for_user(db_session, u.id)
    assert len(all_certs) == 1


def test_ownership_enforced_lookup(db_session):
    u1, a1, att1 = _setup_attempt(db_session, passed=True, score=88.0)
    u2 = User(full_name="Other Learner", email="other@example.com", hashed_password="x")
    db_session.add(u2)
    db_session.commit()
    db_session.refresh(u2)

    service = CertificateService()
    cert = service.issue_if_passed(db_session, att1)

    # u1 can fetch their own certificate.
    assert service.get_owned(db_session, u1.id, cert.id) is not None
    # u2 cannot fetch u1's certificate.
    assert service.get_owned(db_session, u2.id, cert.id) is None
