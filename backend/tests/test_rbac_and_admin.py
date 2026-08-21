"""
test_rbac_and_admin.py
-------------------------
Sprint 4 / Phases 29-30: role-based access control, object-level
ownership authorization, instructor/trainer scoping via
StaffLearnerAssignment, and administrator user management.
"""

import pytest

from tests.conftest import auth_headers


# ---- Role-based access control ----

def test_learner_cannot_access_admin_users_list(client, learner_user):
    headers = auth_headers(client, learner_user["email"])
    res = client.get("/admin/users", headers=headers)
    assert res.status_code == 403


def test_instructor_cannot_access_admin_users_list(client, instructor_user):
    headers = auth_headers(client, instructor_user["email"])
    res = client.get("/admin/users", headers=headers)
    assert res.status_code == 403


def test_administrator_can_access_admin_users_list(client, admin_user):
    headers = auth_headers(client, admin_user["email"])
    res = client.get("/admin/users", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert "users" in body and "total" in body


def test_learner_cannot_access_staff_learners_route(client, learner_user):
    headers = auth_headers(client, learner_user["email"])
    res = client.get("/staff/learners", headers=headers)
    assert res.status_code == 403


def test_instructor_can_access_staff_learners_route(client, instructor_user):
    headers = auth_headers(client, instructor_user["email"])
    res = client.get("/staff/learners", headers=headers)
    assert res.status_code == 200


def test_trainer_can_access_staff_learners_route(client, trainer_user):
    headers = auth_headers(client, trainer_user["email"])
    res = client.get("/staff/learners", headers=headers)
    assert res.status_code == 200


# ---- Object-level ownership: instructor/trainer <-> learner assignment ----

def test_unassigned_instructor_cannot_view_learner_progress(client, instructor_user, learner_user):
    headers = auth_headers(client, instructor_user["email"])
    res = client.get(f"/staff/learners/{learner_user['id']}/progress", headers=headers)
    assert res.status_code == 403


def test_assigned_instructor_can_view_learner_progress(client, instructor_user, learner_user, admin_user, db_session):
    from app.repositories.assignment_repository import AssignmentRepository

    AssignmentRepository(db_session).create(staff_user_id=instructor_user["id"], learner_user_id=learner_user["id"])
    db_session.commit()

    headers = auth_headers(client, instructor_user["email"])
    res = client.get(f"/staff/learners/{learner_user['id']}/progress", headers=headers)
    assert res.status_code == 200


def test_instructor_assigned_to_one_learner_cannot_view_a_different_learner(
    client, instructor_user, learner_user, other_learner_user, db_session
):
    from app.repositories.assignment_repository import AssignmentRepository

    AssignmentRepository(db_session).create(staff_user_id=instructor_user["id"], learner_user_id=learner_user["id"])
    db_session.commit()

    headers = auth_headers(client, instructor_user["email"])
    res = client.get(f"/staff/learners/{other_learner_user['id']}/progress", headers=headers)
    assert res.status_code == 403


def test_administrator_can_view_any_learner_progress_without_assignment(client, admin_user, learner_user):
    headers = auth_headers(client, admin_user["email"])
    res = client.get(f"/staff/learners/{learner_user['id']}/progress", headers=headers)
    assert res.status_code == 200


# ---- Admin user management ----

def test_admin_can_change_a_users_role(client, admin_user, learner_user):
    headers = auth_headers(client, admin_user["email"])
    res = client.patch(f"/admin/users/{learner_user['id']}/role", json={"role": "instructor"}, headers=headers)
    assert res.status_code == 200
    assert res.json()["role"] == "instructor"


def test_admin_cannot_demote_the_last_administrator(client, admin_user):
    headers = auth_headers(client, admin_user["email"])
    res = client.patch(f"/admin/users/{admin_user['id']}/role", json={"role": "learner"}, headers=headers)
    assert res.status_code == 409


def test_admin_can_deactivate_a_user(client, admin_user, learner_user):
    headers = auth_headers(client, admin_user["email"])
    res = client.patch(f"/admin/users/{learner_user['id']}/status", json={"is_active": False}, headers=headers)
    assert res.status_code == 200
    assert res.json()["is_active"] is False

    # Deactivated learner can no longer log in.
    login = client.post("/auth/login", json={"email": learner_user["email"], "password": "testpass123"})
    assert login.status_code == 401


def test_admin_cannot_deactivate_own_account(client, admin_user):
    headers = auth_headers(client, admin_user["email"])
    res = client.patch(f"/admin/users/{admin_user['id']}/status", json={"is_active": False}, headers=headers)
    assert res.status_code == 409


def test_learner_cannot_change_roles(client, learner_user, other_learner_user):
    headers = auth_headers(client, learner_user["email"])
    res = client.patch(f"/admin/users/{other_learner_user['id']}/role", json={"role": "administrator"}, headers=headers)
    assert res.status_code == 403


# ---- Profile management (Phase 12): allow-list schema ----

def test_learner_can_update_own_profile(client, learner_user):
    headers = auth_headers(client, learner_user["email"])
    res = client.patch("/profile", json={"preferred_language": "es-ES", "learning_level": "beginner"}, headers=headers)
    assert res.status_code == 200
    assert res.json()["preferred_language"] == "es-ES"


def test_profile_update_cannot_smuggle_role_field(client, learner_user, db_session):
    """PATCH /profile has no `role` (or password_hash/is_active) field on
    its schema at all - submitting one is silently ignored, not applied."""
    from app.repositories.user_repository import UserRepository

    headers = auth_headers(client, learner_user["email"])
    res = client.patch(
        "/profile",
        json={"preferred_language": "en-US", "role": "administrator", "is_active": False},
        headers=headers,
    )
    assert res.status_code == 200

    user = UserRepository(db_session).get_by_id(learner_user["id"])
    assert user.role.value == "learner"
    assert user.is_active is True
