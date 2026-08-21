"""
test_analytics_api.py
------------------------
Sprint 6 / Phase 34/36: analytics API smoke tests + authorization
tests, against the real app + a real (test-transaction-scoped)
PostgreSQL database, reusing Sprint 4's RBAC fixtures/helpers.
"""

from tests.conftest import auth_headers


# ---------------------------------------------------------------------
# Phase 34: basic API smoke - every endpoint responds for a real (cold-
# start) learner without erroring.
# ---------------------------------------------------------------------

def test_overview_endpoint_works_for_new_learner(client, learner_user):
    headers = auth_headers(client, learner_user["email"])
    res = client.get("/analytics/me/overview", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert body["performance_score"]["data_quality"] == "insufficient"
    assert body["performance_score"]["overall_score"] >= 0


def test_signs_endpoint_works(client, learner_user):
    headers = auth_headers(client, learner_user["email"])
    res = client.get("/analytics/me/signs", headers=headers)
    assert res.status_code == 200
    assert "signs" in res.json()


def test_trends_endpoint_accepts_window_param(client, learner_user):
    headers = auth_headers(client, learner_user["email"])
    for window in ("7d", "30d", "all"):
        res = client.get(f"/analytics/me/trends?window={window}", headers=headers)
        assert res.status_code == 200
        assert res.json()["window"] == window


def test_errors_and_confusions_endpoints_work(client, learner_user):
    headers = auth_headers(client, learner_user["email"])
    assert client.get("/analytics/me/errors", headers=headers).status_code == 200
    assert client.get("/analytics/me/confusions", headers=headers).status_code == 200


def test_learning_velocity_endpoint_works(client, learner_user):
    headers = auth_headers(client, learner_user["email"])
    res = client.get("/analytics/me/learning-velocity", headers=headers)
    assert res.status_code == 200
    assert res.json()["velocity_trend"] == "INSUFFICIENT_DATA"


def test_performance_score_endpoint_returns_0_to_100(client, learner_user):
    headers = auth_headers(client, learner_user["email"])
    res = client.get("/analytics/me/performance-score", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert 0 <= body["overall_score"] <= 100


def test_recommendations_endpoint_cold_start(client, learner_user):
    headers = auth_headers(client, learner_user["email"])
    res = client.get("/recommendations/me", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert body["cold_start"] is True
    assert 1 <= len(body["recommendations"]) <= 5


def test_analytics_requires_authentication(client):
    res = client.get("/analytics/me/overview")
    assert res.status_code == 401


# ---------------------------------------------------------------------
# Phase 36: authorization
# ---------------------------------------------------------------------

def test_learner_cannot_request_another_learners_analytics_via_staff_route(client, learner_user, other_learner_user):
    """A learner has no access to the staff-only analytics route at all -
    confirms the object-level authorization gate applies even before an
    ownership check would matter."""
    headers = auth_headers(client, learner_user["email"])
    res = client.get(f"/staff/learners/{other_learner_user['id']}/analytics/overview", headers=headers)
    assert res.status_code == 403


def test_instructor_can_access_assigned_learner_analytics(client, instructor_user, learner_user, db_session):
    from app.repositories.assignment_repository import AssignmentRepository

    AssignmentRepository(db_session).create(staff_user_id=instructor_user["id"], learner_user_id=learner_user["id"])
    db_session.commit()

    headers = auth_headers(client, instructor_user["email"])
    res = client.get(f"/staff/learners/{learner_user['id']}/analytics/overview", headers=headers)
    assert res.status_code == 200
    assert "performance_score" in res.json()


def test_instructor_cannot_access_unrelated_learner_analytics(client, instructor_user, learner_user, other_learner_user, db_session):
    from app.repositories.assignment_repository import AssignmentRepository

    AssignmentRepository(db_session).create(staff_user_id=instructor_user["id"], learner_user_id=learner_user["id"])
    db_session.commit()

    headers = auth_headers(client, instructor_user["email"])
    res = client.get(f"/staff/learners/{other_learner_user['id']}/analytics/overview", headers=headers)
    assert res.status_code == 403


def test_trainer_follows_same_authorized_access_as_instructor(client, trainer_user, learner_user, db_session):
    from app.repositories.assignment_repository import AssignmentRepository

    headers = auth_headers(client, trainer_user["email"])
    unassigned = client.get(f"/staff/learners/{learner_user['id']}/analytics/overview", headers=headers)
    assert unassigned.status_code == 403

    AssignmentRepository(db_session).create(staff_user_id=trainer_user["id"], learner_user_id=learner_user["id"])
    db_session.commit()

    assigned = client.get(f"/staff/learners/{learner_user['id']}/analytics/overview", headers=headers)
    assert assigned.status_code == 200


def test_administrator_can_access_any_learner_analytics_without_assignment(client, admin_user, learner_user):
    headers = auth_headers(client, admin_user["email"])
    res = client.get(f"/admin/learners/{learner_user['id']}/analytics/overview", headers=headers)
    assert res.status_code == 200


def test_learner_cannot_access_admin_learner_analytics_route(client, learner_user, other_learner_user):
    headers = auth_headers(client, learner_user["email"])
    res = client.get(f"/admin/learners/{other_learner_user['id']}/analytics/overview", headers=headers)
    assert res.status_code == 403


def test_recommendations_endpoint_also_protected_for_staff(client, instructor_user, learner_user, other_learner_user, db_session):
    from app.repositories.assignment_repository import AssignmentRepository

    AssignmentRepository(db_session).create(staff_user_id=instructor_user["id"], learner_user_id=learner_user["id"])
    db_session.commit()

    headers = auth_headers(client, instructor_user["email"])
    assert client.get(f"/staff/learners/{learner_user['id']}/recommendations", headers=headers).status_code == 200
    assert client.get(f"/staff/learners/{other_learner_user['id']}/recommendations", headers=headers).status_code == 403
