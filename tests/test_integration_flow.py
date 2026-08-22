"""
Integration test for the auth + database + assessment flow.

Run with:  pytest tests/ -v

This does NOT test model *accuracy* (that's what experiments/ and
train_models.py are for) — it tests that registration, JWT login,
role-based access control, and the assessment endpoint's per-user database
persistence all actually work together.
"""
import os
import sys
from pathlib import Path

import cv2
import joblib
import numpy as np
import pytest
from fastapi.testclient import TestClient
from sklearn.ensemble import RandomForestClassifier

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# Dedicated test database — never touches your real dev data.
TEST_DB_PATH = PROJECT_ROOT / "test_sign_language_platform.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"

MODEL_PATH = PROJECT_ROOT / "random_forest_v1.pkl"


@pytest.fixture(scope="session", autouse=True)
def ensure_model_exists():
    """
    The app loads a model file at import time. If you already have a real
    trained model in place, this fixture leaves it alone. If not, it drops
    in a throwaway placeholder just so the plumbing (auth/DB/routing) is
    testable independently of model accuracy, then removes it afterward.
    """
    created_placeholder = False
    if not MODEL_PATH.exists():
        X = np.random.rand(100, 63)
        y = np.random.choice(list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"), 100)
        clf = RandomForestClassifier(n_estimators=5, random_state=42).fit(X, y)
        joblib.dump(clf, MODEL_PATH)
        created_placeholder = True

    yield

    if created_placeholder:
        MODEL_PATH.unlink(missing_ok=True)


@pytest.fixture(scope="session")
def client(ensure_model_exists):
    from app import app
    with TestClient(app) as c:
        yield c
    TEST_DB_PATH.unlink(missing_ok=True)


def test_health_check(client):
    r = client.get("/")
    assert r.status_code == 200


def test_full_auth_and_assessment_flow(client):
    # --- Registration ---
    r = client.post("/api/v1/auth/register", json={
        "full_name": "Asha Learner",
        "email": "asha@example.com",
        "password": "SecurePass123",
        "role": "learner",
    })
    assert r.status_code == 201

    r = client.post("/api/v1/auth/register", json={  # duplicate email
        "full_name": "Asha Again",
        "email": "asha@example.com",
        "password": "SecurePass123",
        "role": "learner",
    })
    assert r.status_code == 400

    r = client.post("/api/v1/auth/register", json={
        "full_name": "Priya Admin",
        "email": "priya@example.com",
        "password": "AdminPass123",
        "role": "admin",
    })
    assert r.status_code == 201

    # --- Login ---
    r = client.post("/api/v1/auth/login", data={"username": "asha@example.com", "password": "SecurePass123"})
    assert r.status_code == 200
    learner_headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

    r = client.post("/api/v1/auth/login", data={"username": "asha@example.com", "password": "WrongPassword"})
    assert r.status_code == 401

    # --- /me ---
    r = client.get("/api/v1/auth/me", headers=learner_headers)
    assert r.status_code == 200
    assert r.json()["role"] == "learner"

    r = client.get("/api/v1/auth/me")  # no token
    assert r.status_code == 401

    # --- RBAC ---
    r = client.get("/api/v1/auth/users", headers=learner_headers)
    assert r.status_code == 403  # learners can't list users

    r = client.post("/api/v1/auth/login", data={"username": "priya@example.com", "password": "AdminPass123"})
    admin_headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    r = client.get("/api/v1/auth/users", headers=admin_headers)
    assert r.status_code == 200
    emails = [u["email"] for u in r.json()]
    assert "asha@example.com" in emails and "priya@example.com" in emails
    # >= 2, not == 2: a seeded system admin account also exists (see app.py _seed_starter_content)

    # --- Assessment endpoint requires auth ---
    blank_frame = np.zeros((480, 640, 3), dtype=np.uint8)
    _, buf = cv2.imencode(".jpg", blank_frame)
    files = {"file": ("capture.jpg", buf.tobytes(), "image/jpeg")}

    r = client.post("/api/v1/assessment/submit", data={"expected_gesture": "A"}, files=files)
    assert r.status_code == 401

    # --- Assessment works when authenticated (no hand in frame -> graceful reject, not a crash) ---
    r = client.post(
        "/api/v1/assessment/submit",
        data={"expected_gesture": "A"},
        files=files,
        headers=learner_headers,
    )
    assert r.status_code == 200
    assert r.json()["status"] == "error"

    # --- Dashboard is readable ---
    r = client.get("/api/v1/assessment/dashboard", headers=learner_headers)
    assert r.status_code == 200
    assert "profile" in r.json()["data"]


# ============================================================
# Feedback engine wiring (services/feedback_service.py)
# ============================================================

class _FakeLandmark:
    def __init__(self, x, y):
        self.x, self.y = x, y


def _make_fist_landmarks():
    """21 points shaped like a closed fist with the thumb tucked in."""
    pts = {i: _FakeLandmark(0.5, 0.5) for i in range(21)}
    for tip, pip in [(8, 6), (12, 10), (16, 14), (20, 18)]:
        pts[tip] = _FakeLandmark(0.5, 0.6)  # tip.y > pip.y -> curled (correct for 'A')
        pts[pip] = _FakeLandmark(0.5, 0.5)
    pts[4] = _FakeLandmark(0.50, 0.5)   # thumb tip
    pts[5] = _FakeLandmark(0.505, 0.5)  # thumb tucked in -> should trigger "extend your thumb"
    return [pts[i] for i in range(21)]


def test_feedback_service_flags_untucked_thumb_for_letter_A():
    from services import feedback_service
    result = feedback_service.generate_structural_feedback("A", "B", _make_fist_landmarks())
    assert any("thumb" in msg.lower() for msg in result)


def test_feedback_service_silent_for_unsupported_letters():
    from services import feedback_service
    # 'Z' has no rule in FeedbackEngine — should not fabricate feedback
    assert feedback_service.generate_structural_feedback("Z", "Q", _make_fist_landmarks()) == []


def test_feedback_service_silent_when_correct():
    from services import feedback_service
    assert feedback_service.generate_structural_feedback("A", "A", _make_fist_landmarks()) == []


# ============================================================
# Reports & Export (routers/reports.py)
# ============================================================

def test_report_requires_data_first(client):
    """A freshly registered user with zero attempts should get a clear 404, not a crash."""
    r = client.post("/api/v1/auth/register", json={
        "full_name": "Fresh User", "email": "fresh@example.com",
        "password": "SecurePass123", "role": "learner",
    })
    assert r.status_code == 201
    r = client.post("/api/v1/auth/login", data={"username": "fresh@example.com", "password": "SecurePass123"})
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

    r = client.get("/api/v1/reports/me?format=json", headers=headers)
    assert r.status_code == 404


def test_report_generation_all_formats(client):
    from database import SessionLocal
    from models import User, AssessmentRecord

    db = SessionLocal()
    user = db.query(User).filter(User.email == "asha@example.com").first()
    for letter, correct, conf, ms in [("A", True, 0.95, 120), ("A", False, 0.4, 200), ("B", True, 0.88, 150)]:
        db.add(AssessmentRecord(
            user_id=user.id, expected_gesture=letter, predicted_gesture=letter if correct else "X",
            is_correct=correct, confidence_score=conf, response_time_ms=ms,
        ))
    db.commit()
    db.close()

    r = client.post("/api/v1/auth/login", data={"username": "asha@example.com", "password": "SecurePass123"})
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}

    for fmt, content_type in [
        ("json", "application/json"),
        ("xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
        ("pdf", "application/pdf"),
    ]:
        r = client.get(f"/api/v1/reports/me?format={fmt}", headers=headers)
        assert r.status_code == 200, f"format={fmt} failed: {r.text}"
        assert r.headers["content-type"].startswith(content_type)
        assert len(r.content) > 0


# ============================================================
# Course & Lesson Management (routers/courses.py)
# ============================================================

def _login(client, email, password):
    r = client.post("/api/v1/auth/login", data={"username": email, "password": password})
    assert r.status_code == 200
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_course_lifecycle(client):
    # A learner cannot create a course
    learner_headers = _login(client, "asha@example.com", "SecurePass123")
    r = client.post("/api/v1/courses", json={
        "title": "Should Fail", "description": "x", "category": "beginner_sign_language",
    }, headers=learner_headers)
    assert r.status_code == 403

    # Register an instructor
    r = client.post("/api/v1/auth/register", json={
        "full_name": "Ravi Instructor", "email": "ravi@example.com",
        "password": "InstructPass123", "role": "instructor",
    })
    assert r.status_code == 201
    instructor_headers = _login(client, "ravi@example.com", "InstructPass123")

    # Instructor creates a course
    r = client.post("/api/v1/courses", json={
        "title": "Fingerspelling Basics", "description": "Learn A-E",
        "category": "beginner_sign_language",
    }, headers=instructor_headers)
    assert r.status_code == 201
    course_id = r.json()["id"]

    # Adding a lesson with an invalid letter is rejected
    r = client.post(f"/api/v1/courses/{course_id}/lessons", json={
        "title": "Bad Lesson", "target_letters": "A,1,C", "order_index": 0,
    }, headers=instructor_headers)
    assert r.status_code == 422

    # Valid lesson
    r = client.post(f"/api/v1/courses/{course_id}/lessons", json={
        "title": "Letters A-C", "target_letters": "a, b, c", "order_index": 0,
    }, headers=instructor_headers)
    assert r.status_code == 201
    lesson_id = r.json()["id"]
    assert r.json()["target_letters"] == "A,B,C"  # normalized to uppercase

    # A second instructor can't add lessons to someone else's course
    r = client.post("/api/v1/auth/register", json={
        "full_name": "Other Instructor", "email": "other_instr@example.com",
        "password": "OtherPass123", "role": "instructor",
    })
    other_headers = _login(client, "other_instr@example.com", "OtherPass123")
    r = client.post(f"/api/v1/courses/{course_id}/lessons", json={
        "title": "Sneaky Lesson", "target_letters": "D,E", "order_index": 1,
    }, headers=other_headers)
    assert r.status_code == 403

    # Course shows up in the catalog
    r = client.get("/api/v1/courses", headers=learner_headers)
    assert r.status_code == 200
    assert any(c["id"] == course_id for c in r.json())

    # Learner enrolls
    r = client.post(f"/api/v1/courses/{course_id}/enroll", headers=learner_headers)
    assert r.status_code == 200

    # Enrolling again is idempotent, not an error
    r = client.post(f"/api/v1/courses/{course_id}/enroll", headers=learner_headers)
    assert r.status_code == 200

    # Progress starts at 0%
    r = client.get(f"/api/v1/courses/{course_id}/progress", headers=learner_headers)
    assert r.status_code == 200
    assert r.json()["overall_percent_complete"] == 0.0

    # A non-enrolled user can't see progress
    r = client.get(f"/api/v1/courses/{course_id}/progress", headers=other_headers)
    assert r.status_code == 403


def test_lesson_scoped_practice_updates_progress(client):
    learner_headers = _login(client, "asha@example.com", "SecurePass123")

    # Find the course/lesson created in the previous test
    r = client.get("/api/v1/courses", headers=learner_headers)
    course = next(c for c in r.json() if c["title"] == "Fingerspelling Basics")
    lesson = course["lessons"][0]

    # Practice letter 'A' correctly enough times to cross the mastery bar,
    # scoped to this lesson via lesson_id.
    for _ in range(3):
        blank = __import__("numpy").zeros((480, 640, 3), dtype="uint8")
        import cv2 as _cv2
        _, buf = _cv2.imencode(".jpg", blank)
        files = {"file": ("capture.jpg", buf.tobytes(), "image/jpeg")}
        r = client.post(
            "/api/v1/assessment/submit",
            data={"expected_gesture": "A", "lesson_id": str(lesson["id"])},
            files=files,
            headers=learner_headers,
        )
        assert r.status_code == 200
        # Blank frame -> no hand detected -> validation failure, so
        # lesson_progress won't be in an "error" response. That's fine —
        # this loop just proves lesson_id is accepted and doesn't crash
        # the endpoint. Real mastery movement is proven directly below.

    # Directly prove the progress calculation itself (services/course_service.py)
    # by seeding AlphabetStat rows the way real correct attempts would.
    from database import SessionLocal
    from models import User, LearnerProfile, AlphabetStat
    from services import course_service

    db = SessionLocal()
    user = db.query(User).filter(User.email == "asha@example.com").first()
    profile = db.query(LearnerProfile).filter(LearnerProfile.user_id == user.id).first()
    for letter in ["A", "B"]:
        stat = AlphabetStat(profile_id=profile.id, letter=letter, attempts=3, correct=3, avg_confidence=0.9)
        db.add(stat)
    db.commit()

    lesson_obj = course_service.get_lesson(db, lesson["id"])
    progress = course_service.compute_lesson_progress(db, user.id, lesson_obj)
    db.close()

    assert set(progress["mastered_letters"]) == {"A", "B"}
    assert progress["percent_complete"] == round(100 * 2 / 3, 1)  # A, B mastered out of A,B,C


# ============================================================
# Role-based dashboards (routers/dashboard.py)
# ============================================================

def test_learner_dashboard_shows_own_courses_and_insights(client):
    headers = _login(client, "asha@example.com", "SecurePass123")
    r = client.get("/api/v1/dashboard/learner", headers=headers)
    assert r.status_code == 200
    data = r.json()["data"]
    assert "profile" in data and "insights" in data and "courses" in data
    assert any(c["title"] == "Fingerspelling Basics" for c in data["courses"])

    # Wrong role blocked
    instructor_headers = _login(client, "ravi@example.com", "InstructPass123")
    r = client.get("/api/v1/dashboard/learner", headers=instructor_headers)
    assert r.status_code == 403


def test_instructor_dashboard_scoped_to_own_courses_only(client):
    instructor_headers = _login(client, "ravi@example.com", "InstructPass123")
    r = client.get("/api/v1/dashboard/instructor", headers=instructor_headers)
    assert r.status_code == 200
    courses = r.json()["data"]["courses"]
    assert len(courses) == 1
    assert courses[0]["title"] == "Fingerspelling Basics"
    assert courses[0]["enrolled_count"] == 1
    assert courses[0]["learners"][0]["email"] == "asha@example.com"

    # The OTHER instructor (who owns no courses) sees an empty list, not
    # ravi's course — proves this is ownership-scoped, not global.
    other_headers = _login(client, "other_instr@example.com", "OtherPass123")
    r = client.get("/api/v1/dashboard/instructor", headers=other_headers)
    assert r.status_code == 200
    assert r.json()["data"]["courses"] == []


def test_trainer_dashboard_is_platform_wide(client):
    r = client.post("/api/v1/auth/register", json={
        "full_name": "Tara Trainer", "email": "tara@example.com",
        "password": "TrainerPass123", "role": "accessibility_trainer",
    })
    assert r.status_code == 201
    trainer_headers = _login(client, "tara@example.com", "TrainerPass123")

    r = client.get("/api/v1/dashboard/trainer", headers=trainer_headers)
    assert r.status_code == 200
    learners = r.json()["data"]["learners"]
    # Should see ALL learners platform-wide, not scoped to one course
    assert any(l["email"] == "asha@example.com" for l in learners)
    assert any(l["email"] == "fresh@example.com" for l in learners)

    # Learners can't access the trainer dashboard
    learner_headers = _login(client, "asha@example.com", "SecurePass123")
    r = client.get("/api/v1/dashboard/trainer", headers=learner_headers)
    assert r.status_code == 403


def test_admin_dashboard_platform_totals(client):
    admin_headers = _login(client, "priya@example.com", "AdminPass123")
    r = client.get("/api/v1/dashboard/admin", headers=admin_headers)
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["total_users"] >= 6  # asha, priya, ravi, other_instr, fresh, tara
    assert data["users_by_role"]["learner"] >= 2
    assert data["total_courses"] >= 1
    assert data["total_assessment_attempts"] >= 1

    # Instructors can't access the admin dashboard
    instructor_headers = _login(client, "ravi@example.com", "InstructPass123")
    r = client.get("/api/v1/dashboard/admin", headers=instructor_headers)
    assert r.status_code == 403


# ============================================================
# Assessment & Certification (routers/certification.py)
# ============================================================

def test_certification_flow(client):
    from database import SessionLocal
    from models import User, LearnerProfile, AlphabetStat

    learner_headers = _login(client, "asha@example.com", "SecurePass123")
    r = client.get("/api/v1/courses", headers=learner_headers)
    course = next(c for c in r.json() if c["title"] == "Fingerspelling Basics")

    # Not enrolled-check already covered elsewhere; asha IS enrolled from earlier test.
    # Seed near-perfect mastery for A, B, C (the course's letters) so the assessment passes.
    db = SessionLocal()
    user = db.query(User).filter(User.email == "asha@example.com").first()
    profile = db.query(LearnerProfile).filter(LearnerProfile.user_id == user.id).first()
    for stat in profile.alphabet_stats:
        db.delete(stat)  # clear whatever earlier tests left behind
    db.commit()
    for letter in ["A", "B", "C"]:
        db.add(AlphabetStat(profile_id=profile.id, letter=letter, attempts=4, correct=4, avg_confidence=0.95))
    db.commit()
    db.close()

    r = client.post(f"/api/v1/certification/courses/{course['id']}/take-assessment", headers=learner_headers)
    assert r.status_code == 200
    result = r.json()
    assert result["overall_score_percent"] == 100.0
    assert result["passed"] is True
    assert result["certificate_issued"] is True

    r = client.get("/api/v1/certification/my-certificates", headers=learner_headers)
    assert r.status_code == 200
    certs = r.json()
    assert any(c["course_id"] == course["id"] for c in certs)

    # Non-enrolled user can't take the assessment
    other_headers = _login(client, "other_instr@example.com", "OtherPass123")
    r = client.post(f"/api/v1/certification/courses/{course['id']}/take-assessment", headers=other_headers)
    assert r.status_code == 403
