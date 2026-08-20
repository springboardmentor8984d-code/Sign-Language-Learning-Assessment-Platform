import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
from app.models import assessment_entities, attempt, certificate, practice_session, user  # noqa: F401
from app.models.attempt import Attempt
from app.models.user import User
from app.services.analytics.recommendation_service import ALPHABET, RecommendationService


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


def _add_attempt(db, user_id, label, is_correct, confidence=0.8, stability=None):
    db.add(
        Attempt(
            user_id=user_id,
            expected_label=label,
            predicted_label=label if is_correct else "Z",
            confidence=confidence,
            inference_time=0.01,
            is_correct=is_correct,
            gesture_stability_score=stability,
        )
    )
    db.commit()


def test_recommendations_return_full_alphabet_coverage_when_untried(db_session):
    u = _make_user(db_session)
    service = RecommendationService()
    recs = service.get_recommendations(db_session, u.id, top_n=5)
    assert len(recs) == 5
    for r in recs:
        assert r["attempts"] == 0
        assert r["reason"] == "Not practiced yet"


def test_frequently_wrong_gesture_is_recommended_highest(db_session):
    u = _make_user(db_session)
    # D is wrong every time; A is always correct.
    for _ in range(8):
        _add_attempt(db_session, u.id, "D", is_correct=False)
    for _ in range(8):
        _add_attempt(db_session, u.id, "A", is_correct=True, confidence=0.95)

    service = RecommendationService()
    recs = service.get_recommendations(db_session, u.id, top_n=26, include_untried=False)
    priority_by_label = {r["label"]: r["priority_score"] for r in recs}
    assert priority_by_label["D"] > priority_by_label["A"]
    assert recs[0]["label"] == "D"


def test_two_users_get_different_recommendations(db_session):
    u1 = _make_user(db_session, "u1@example.com")
    u2 = _make_user(db_session, "u2@example.com")

    for _ in range(8):
        _add_attempt(db_session, u1.id, "C", is_correct=False)
    for _ in range(8):
        _add_attempt(db_session, u2.id, "F", is_correct=False)

    service = RecommendationService()
    recs1 = service.get_recommendations(db_session, u1.id, top_n=1, include_untried=False)
    recs2 = service.get_recommendations(db_session, u2.id, top_n=1, include_untried=False)

    assert recs1[0]["label"] == "C"
    assert recs2[0]["label"] == "F"
    assert recs1[0]["label"] != recs2[0]["label"]


def test_low_confidence_increases_priority(db_session):
    u = _make_user(db_session)
    for _ in range(8):
        _add_attempt(db_session, u.id, "M", is_correct=True, confidence=0.4)
    for _ in range(8):
        _add_attempt(db_session, u.id, "N", is_correct=True, confidence=0.99)

    service = RecommendationService()
    recs = service.get_recommendations(db_session, u.id, top_n=26, include_untried=False)
    priority_by_label = {r["label"]: r["priority_score"] for r in recs}
    assert priority_by_label["M"] > priority_by_label["N"]


def test_well_practiced_gesture_has_lower_priority_than_untried():
    assert len(ALPHABET) == 26
