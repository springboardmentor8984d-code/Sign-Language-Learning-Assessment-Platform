"""
test_sprint7_dashboards.py
-----------------------------
Sprint 7 / Phases 34-37: instructor/trainer/admin dashboard
functionality, and explicit authorization attacks against the new
surface (Phase 37's "CRITICAL RULE" - object-level authorization must
hold even though frontend role guards exist too).
"""

from tests.conftest import auth_headers


def _assign(client, admin_headers, staff_id, learner_id):
    res = client.post("/admin/assignments", json={"staff_user_id": staff_id, "learner_user_id": learner_id},
                       headers=admin_headers)
    assert res.status_code == 201, res.text


# ---------------------------------------------------------------- #
# Phase 34: instructor tests
# ---------------------------------------------------------------- #

def test_instructor_dashboard_with_no_assignments_is_empty_not_fake(client, instructor_user):
    headers = auth_headers(client, instructor_user["email"])
    res = client.get("/staff/dashboard", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert body["assigned_learners"] == 0
    assert body["learners_needing_attention"] == 0  # Phase 30: real empty state, not fabricated sample data


def test_instructor_learner_list_empty_state(client, instructor_user):
    headers = auth_headers(client, instructor_user["email"])
    res = client.get("/staff/learners", headers=headers)
    assert res.status_code == 200
    assert res.json()["learners"] == []
    assert res.json()["total"] == 0


def test_instructor_sees_assigned_learner_in_list(client, instructor_user, learner_user, admin_user):
    admin_headers = auth_headers(client, admin_user["email"])
    _assign(client, admin_headers, instructor_user["id"], learner_user["id"])

    headers = auth_headers(client, instructor_user["email"])
    res = client.get("/staff/learners", headers=headers)
    assert res.status_code == 200
    ids = [l["id"] for l in res.json()["learners"]]
    assert learner_user["id"] in ids


def test_instructor_can_access_authorized_learner_detail(client, instructor_user, learner_user, admin_user):
    admin_headers = auth_headers(client, admin_user["email"])
    _assign(client, admin_headers, instructor_user["id"], learner_user["id"])

    headers = auth_headers(client, instructor_user["email"])
    res = client.get(f"/staff/learners/{learner_user['id']}/analytics/overview", headers=headers)
    assert res.status_code == 200
    assert "performance_score" in res.json()


def test_instructor_denied_unassigned_learner_detail(client, instructor_user, learner_user):
    """PHASE 37 SECURITY REGRESSION: no assignment exists - must be denied."""
    headers = auth_headers(client, instructor_user["email"])
    res = client.get(f"/staff/learners/{learner_user['id']}/analytics/overview", headers=headers)
    assert res.status_code in (403, 404)


def test_instructor_report_for_assigned_learner(client, instructor_user, learner_user, admin_user):
    admin_headers = auth_headers(client, admin_user["email"])
    _assign(client, admin_headers, instructor_user["id"], learner_user["id"])
    headers = auth_headers(client, instructor_user["email"])
    res = client.get(f"/staff/learners/{learner_user['id']}/report", headers=headers)
    assert res.status_code == 404  # no assessment data yet - correct honest response, not a crash


def test_instructor_report_for_unrelated_learner_denied(client, instructor_user, learner_user):
    headers = auth_headers(client, instructor_user["email"])
    res = client.get(f"/staff/learners/{learner_user['id']}/report", headers=headers)
    assert res.status_code in (403, 404) and res.status_code != 200


def test_needs_attention_is_explainable_not_a_bare_score(client, instructor_user, learner_user, admin_user):
    admin_headers = auth_headers(client, admin_user["email"])
    _assign(client, admin_headers, instructor_user["id"], learner_user["id"])
    headers = auth_headers(client, instructor_user["email"])
    res = client.get(f"/staff/learners/{learner_user['id']}/needs-attention", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert "needs_attention" in body and "reasons" in body
    assert isinstance(body["reasons"], list)
    assert body["needs_attention"] is False  # a brand-new learner has no signals yet


# ---------------------------------------------------------------- #
# Phase 35: trainer tests
# ---------------------------------------------------------------- #

def test_trainer_denied_unassigned_learner(client, trainer_user, learner_user):
    headers = auth_headers(client, trainer_user["email"])
    res = client.get(f"/staff/learners/{learner_user['id']}/analytics/errors", headers=headers)
    assert res.status_code in (403, 404)


def test_trainer_gesture_insights_for_assigned_learner(client, trainer_user, learner_user, admin_user):
    admin_headers = auth_headers(client, admin_user["email"])
    _assign(client, admin_headers, trainer_user["id"], learner_user["id"])
    headers = auth_headers(client, trainer_user["email"])
    res = client.get(f"/staff/learners/{learner_user['id']}/analytics/errors", headers=headers)
    assert res.status_code == 200


def test_trainer_can_create_and_read_staff_note(client, trainer_user, learner_user, admin_user):
    admin_headers = auth_headers(client, admin_user["email"])
    _assign(client, admin_headers, trainer_user["id"], learner_user["id"])
    headers = auth_headers(client, trainer_user["email"])

    res = client.post(f"/staff/learners/{learner_user['id']}/notes", json={"note": "Thumb tucked too far in on 'A'."},
                       headers=headers)
    assert res.status_code == 201

    res = client.get(f"/staff/learners/{learner_user['id']}/notes", headers=headers)
    assert res.status_code == 200
    notes = res.json()
    assert len(notes) == 1
    assert notes[0]["author_role"] == "accessibility_trainer"
    assert notes[0]["note"] == "Thumb tucked too far in on 'A'."


def test_staff_note_creation_denied_for_unassigned_learner(client, trainer_user, learner_user):
    headers = auth_headers(client, trainer_user["email"])
    res = client.post(f"/staff/learners/{learner_user['id']}/notes", json={"note": "test"}, headers=headers)
    assert res.status_code in (403, 404)


def test_trainer_recommendations_for_assigned_learner(client, trainer_user, learner_user, admin_user):
    admin_headers = auth_headers(client, admin_user["email"])
    _assign(client, admin_headers, trainer_user["id"], learner_user["id"])
    headers = auth_headers(client, trainer_user["email"])
    res = client.get(f"/staff/learners/{learner_user['id']}/recommendations", headers=headers)
    assert res.status_code == 200


# ---------------------------------------------------------------- #
# Phase 36: admin tests
# ---------------------------------------------------------------- #

def test_admin_user_listing_and_pagination(client, admin_user, learner_user):
    headers = auth_headers(client, admin_user["email"])
    res = client.get("/admin/users", params={"page": 1, "page_size": 1}, headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert len(body["users"]) <= 1
    assert body["total"] >= 2  # at least admin + learner fixtures


def test_admin_role_filtering(client, admin_user, instructor_user):
    headers = auth_headers(client, admin_user["email"])
    res = client.get("/admin/users", params={"role": "instructor"}, headers=headers)
    assert res.status_code == 200
    assert all(u["role"] == "instructor" for u in res.json()["users"])


def test_learner_cannot_change_own_role(client, learner_user):
    headers = auth_headers(client, learner_user["email"])
    res = client.patch(f"/admin/users/{learner_user['id']}/role", json={"role": "administrator"}, headers=headers)
    assert res.status_code == 403


def test_instructor_cannot_change_roles(client, instructor_user, learner_user):
    headers = auth_headers(client, instructor_user["email"])
    res = client.patch(f"/admin/users/{learner_user['id']}/role", json={"role": "instructor"}, headers=headers)
    assert res.status_code == 403


def test_admin_can_deactivate_account(client, admin_user, learner_user):
    headers = auth_headers(client, admin_user["email"])
    res = client.patch(f"/admin/users/{learner_user['id']}/status", json={"is_active": False}, headers=headers)
    assert res.status_code == 200
    assert res.json()["is_active"] is False


def test_duplicate_assignment_prevented(client, admin_user, instructor_user, learner_user):
    headers = auth_headers(client, admin_user["email"])
    r1 = client.post("/admin/assignments", json={"staff_user_id": instructor_user["id"], "learner_user_id": learner_user["id"]}, headers=headers)
    assert r1.status_code == 201
    r2 = client.post("/admin/assignments", json={"staff_user_id": instructor_user["id"], "learner_user_id": learner_user["id"]}, headers=headers)
    assert r2.status_code == 201  # idempotent reactivation, not a duplicate row (create() upserts is_active=True)

    listed = client.get("/admin/assignments", headers=headers).json()
    matching = [a for a in listed if a["staff_user_id"] == instructor_user["id"] and a["learner_user_id"] == learner_user["id"]]
    assert len(matching) == 1  # exactly one row, never duplicated


def test_assignment_removal_denies_access_immediately(client, admin_user, instructor_user, learner_user):
    """PHASE 18/37: removing an assignment must immediately deny access - no stale grace period."""
    admin_headers = auth_headers(client, admin_user["email"])
    _assign(client, admin_headers, instructor_user["id"], learner_user["id"])

    staff_headers = auth_headers(client, instructor_user["email"])
    ok = client.get(f"/staff/learners/{learner_user['id']}/analytics/overview", headers=staff_headers)
    assert ok.status_code == 200

    res = client.request("DELETE", "/admin/assignments",
                          json={"staff_user_id": instructor_user["id"], "learner_user_id": learner_user["id"]},
                          headers=admin_headers)
    assert res.status_code == 204

    denied = client.get(f"/staff/learners/{learner_user['id']}/analytics/overview", headers=staff_headers)
    assert denied.status_code in (403, 404)


def test_course_activation_and_deactivation(client, admin_user):
    headers = auth_headers(client, admin_user["email"])
    res = client.patch("/admin/courses/asl-alphabet-fundamentals/status", params={"is_active": False}, headers=headers)
    assert res.status_code == 200
    assert res.json()["is_active"] is False
    res = client.patch("/admin/courses/asl-alphabet-fundamentals/status", params={"is_active": True}, headers=headers)
    assert res.json()["is_active"] is True


def test_admin_cannot_fabricate_ai_recognition_support(client, admin_user):
    """PHASE 21: recognition_available/model_label must come from the real
    model, never from the request body, even for an admin."""
    headers = auth_headers(client, admin_user["email"])
    res = client.post("/admin/lessons/10", json={
        "module_id": "asl-alpha-m2", "slug": "asl-letter-j", "sign": "J", "title": "Letter J",
        "difficulty": "Beginner", "recognition_mode": "dynamic", "display_order": 10,
    }, headers=headers)
    assert res.status_code == 200
    assert res.json()["recognition_available"] is False  # dynamic sign - never becomes true through CMS editing


def test_audit_log_records_role_change(client, admin_user, learner_user):
    headers = auth_headers(client, admin_user["email"])
    client.patch(f"/admin/users/{learner_user['id']}/role", json={"role": "instructor"}, headers=headers)

    res = client.get("/admin/audit-log", params={"action": "USER_ROLE_CHANGED"}, headers=headers)
    assert res.status_code == 200
    entries = res.json()["entries"]
    assert any(e["resource_id"] == learner_user["id"] for e in entries)


def test_audit_log_has_no_write_route():
    """PHASE 26: no PUT/DELETE audit-log route exists anywhere - enforced
    by omission (checked directly against the route table, not just behavior)."""
    from app.main import app
    paths_and_methods = set()
    for route in app.routes:
        if hasattr(route, "path") and "/admin/audit-log" in route.path:
            paths_and_methods.update((route.path, m) for m in (route.methods or []))
    assert not any(m in ("PUT", "DELETE", "PATCH") for _, m in paths_and_methods)


def test_admin_platform_analytics_uses_real_aggregates(client, admin_user, learner_user):
    headers = auth_headers(client, admin_user["email"])
    res = client.get("/admin/analytics/platform", headers=headers)
    assert res.status_code == 200
    body = res.json()
    assert body["total_users"] >= 2
    assert "users_by_role" in body


def test_difficult_signs_requires_minimum_samples(client, admin_user):
    headers = auth_headers(client, admin_user["email"])
    res = client.get("/admin/analytics/difficult-signs", params={"min_samples": 5}, headers=headers)
    assert res.status_code == 200
    for entry in res.json():
        assert entry["sample_count"] >= 5  # Phase 23: never declares a sign difficult from too little data


def test_admin_system_status_hides_secrets(client, admin_user):
    headers = auth_headers(client, admin_user["email"])
    res = client.get("/admin/system/status", headers=headers)
    assert res.status_code == 200
    body = res.json()
    serialized = str(body).lower()
    assert "secret" not in serialized
    assert "password" not in serialized
    assert "database_url" not in serialized


# ---------------------------------------------------------------- #
# Phase 37: explicit authorization attacks
# ---------------------------------------------------------------- #

def test_learner_cannot_call_admin_users(client, learner_user):
    headers = auth_headers(client, learner_user["email"])
    assert client.get("/admin/users", headers=headers).status_code == 403


def test_instructor_cannot_call_admin_users(client, instructor_user):
    headers = auth_headers(client, instructor_user["email"])
    assert client.get("/admin/users", headers=headers).status_code == 403


def test_trainer_cannot_change_roles(client, trainer_user, learner_user):
    headers = auth_headers(client, trainer_user["email"])
    res = client.patch(f"/admin/users/{learner_user['id']}/role", json={"role": "administrator"}, headers=headers)
    assert res.status_code == 403


def test_instructor_a_cannot_view_learner_not_assigned_to_them(
    client, instructor_user, learner_user, other_learner_user, admin_user
):
    """Instructor A assigned to learner_user only - must NOT see other_learner_user."""
    admin_headers = auth_headers(client, admin_user["email"])
    _assign(client, admin_headers, instructor_user["id"], learner_user["id"])

    headers = auth_headers(client, instructor_user["email"])
    ok = client.get(f"/staff/learners/{learner_user['id']}/progress", headers=headers)
    assert ok.status_code == 200
    denied = client.get(f"/staff/learners/{other_learner_user['id']}/progress", headers=headers)
    assert denied.status_code in (403, 404)


def test_learner_cannot_call_staff_notes_endpoint(client, learner_user, other_learner_user):
    headers = auth_headers(client, learner_user["email"])
    res = client.post(f"/staff/learners/{other_learner_user['id']}/notes", json={"note": "x"}, headers=headers)
    assert res.status_code == 403
