from app.content.course_service import CourseService
from app.services.auth_dependency import get_current_user


def _override_auth(client, user):
    from app.main import app
    app.dependency_overrides[get_current_user] = lambda: user
    return app


def test_static_supported_letter_is_practice_available(db_session):
    capability = CourseService(db_session).get_practice_capability(1)  # A
    assert capability.practice_available is True
    assert capability.reason is None


def test_dynamic_letter_is_never_practice_available(db_session):
    capability = CourseService(db_session).get_practice_capability(10)  # J
    assert capability.practice_available is False
    assert capability.reason == "DYNAMIC_RECOGNITION_NOT_AVAILABLE"
    assert "motion" in capability.message.lower()


def test_nonexistent_lesson_capability_is_a_clean_denial_not_a_crash(db_session):
    capability = CourseService(db_session).get_practice_capability(99999)
    assert capability.practice_available is False
    assert capability.reason == "LESSON_NOT_FOUND"


def test_practice_start_api_returns_capability_denial_for_dynamic_sign(client, test_user):
    app = _override_auth(client, test_user)
    try:
        r = client.post("/practice/start", params={"lesson_id": 10})  # J
        assert r.status_code == 200  # never a 500 for a normal unsupported-learning scenario
        body = r.json()
        assert body["practice_available"] is False
        assert body["reason"] == "DYNAMIC_RECOGNITION_NOT_AVAILABLE"
        assert "session_id" not in body  # no session was created
    finally:
        app.dependency_overrides.clear()


def test_practice_start_api_creates_a_real_session_for_supported_sign(client, test_user):
    app = _override_auth(client, test_user)
    try:
        r = client.post("/practice/start", params={"lesson_id": 1})  # A
        assert r.status_code == 200
        body = r.json()
        assert "session_id" in body
        assert body["lesson_id"] == 1
    finally:
        app.dependency_overrides.clear()


def test_practice_capability_endpoint(client):
    r = client.get("/lessons/10/practice-capability")
    assert r.status_code == 200
    assert r.json()["practice_available"] is False


def test_next_supported_lesson_skips_dynamic_letters(client):
    # I (id 9) -> next is J (dynamic, id 10) in strict sequence, but the
    # next SUPPORTED lesson should skip past J to K (id 11).
    r = client.get("/lessons/9/next-supported-lesson")
    assert r.status_code == 200
    assert r.json()["sign"] == "K"
