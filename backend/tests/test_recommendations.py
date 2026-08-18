import pytest
import uuid
from datetime import datetime, timedelta
from app.db.session import SessionLocal, engine
from app.db.models import Base, User, AttemptLog
from app.models.course import Course, Module, Lesson, Enrollment, DifficultyLevel, SignType
from app.services.recommendations import get_streak_metrics, generate_recommendations

@pytest.fixture
def db_session():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def test_streak_calculation(db_session):
    # Create test user with unique email
    email = f"streak_{uuid.uuid4().hex[:8]}@example.com"
    user = User(email=email, hashed_password="pw")
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    today = datetime.utcnow()
    yesterday = today - timedelta(days=1)
    two_days_ago = today - timedelta(days=2)

    # Insert attempt logs for today, yesterday, and two days ago
    for dt in [today, yesterday, two_days_ago]:
        log = AttemptLog(user_id=user.id, sign_id="A", score=90.0, is_correct=True, timestamp=dt)
        db_session.add(log)
    db_session.commit()

    streak_data = get_streak_metrics(user.id, db_session)
    assert streak_data["current_streak"] >= 3
    assert streak_data["longest_streak"] >= 3

def test_generate_recommendations(db_session):
    email = f"rec_{uuid.uuid4().hex[:8]}@example.com"
    user = User(email=email, hashed_password="pw")
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    # Insert low score attempts on sign_B to trigger weak area remediation
    for i in range(4):
        log = AttemptLog(user_id=user.id, sign_id="B", score=45.0, is_correct=False, timestamp=datetime.utcnow() - timedelta(minutes=i))
        db_session.add(log)
    db_session.commit()

    recs = generate_recommendations(user.id, db_session)
    assert isinstance(recs, list)
    assert len(recs) > 0
    # Should have a remediation recommendation for sign B
    has_remediation = any(r["type"] == "REMEDIATION" for r in recs)
    assert has_remediation
