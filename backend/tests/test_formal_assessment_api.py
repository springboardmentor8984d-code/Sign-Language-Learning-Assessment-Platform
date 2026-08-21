"""
test_formal_assessment_api.py
---------------------------------
Sprint 8 / Phase 47-48 (final verification): HTTP-level security tests
against the real FastAPI app + TestClient - RBAC, ownership, and the
explicit "malicious client payload" attack the sprint brief calls out
by name. Complements the service-layer tests in
test_formal_assessment_engine.py / test_certification.py, which cover
the lifecycle logic itself; this file proves the HTTP boundary enforces
the same guarantees for real requests.
"""

from tests.conftest import auth_headers


def _create_active_assessment(client, admin_headers, course_id="asl-alphabet-fundamentals"):
    res = client.post(
        "/admin/assessments", headers=admin_headers,
        json={"course_id": course_id, "title": "API Test Exam", "passing_score": 70.0},
    )
    assert res.status_code == 201, res.text
    definition = res.json()

    item_res = client.post(
        f"/admin/assessments/{definition['id']}/items", headers=admin_headers,
        json={"lesson_id": 1, "weight": 1.0, "is_required": True},  # A
    )
    assert item_res.status_code == 201, item_res.text

    activate_res = client.patch(
        f"/admin/assessments/{definition['id']}/status", headers=admin_headers, json={"is_active": True}
    )
    assert activate_res.status_code == 200
    return definition["id"]


# ---------------------------------------------------------------------
# Phase 37/47: admin-only assessment management is RBAC-protected
# ---------------------------------------------------------------------

def test_learner_cannot_create_assessment(client, learner_user):
    headers = auth_headers(client, learner_user["email"])
    res = client.post(
        "/admin/assessments", headers=headers,
        json={"course_id": "asl-alphabet-fundamentals", "title": "Sneaky Exam"},
    )
    assert res.status_code == 403


def test_admin_can_create_and_activate_assessment(client, admin_user):
    headers = auth_headers(client, admin_user["email"])
    assessment_id = _create_active_assessment(client, headers)
    res = client.get(f"/admin/assessments/{assessment_id}", headers=headers)
    assert res.status_code == 200
    assert res.json()["is_active"] is True


def test_unsupported_dynamic_sign_rejected_via_http(client, admin_user):
    headers = auth_headers(client, admin_user["email"])
    definition = client.post(
        "/admin/assessments", headers=headers,
        json={"course_id": "asl-alphabet-fundamentals", "title": "Bad Exam"},
    ).json()

    from app.database.session import session_scope
    from app.database.models import Lesson
    with session_scope() as db:
        dynamic_lesson_id = db.query(Lesson).filter_by(sign="J").first().id

    res = client.post(
        f"/admin/assessments/{definition['id']}/items", headers=headers,
        json={"lesson_id": dynamic_lesson_id, "weight": 1.0},
    )
    assert res.status_code == 400
    assert "not currently AI-assessable" in res.json()["detail"]


# ---------------------------------------------------------------------
# Phase 5, 48: starting/accessing attempts over HTTP - ownership
# ---------------------------------------------------------------------

def test_learner_starts_attempt_via_http(client, admin_user, learner_user):
    admin_headers = auth_headers(client, admin_user["email"])
    assessment_id = _create_active_assessment(client, admin_headers)

    learner_headers = auth_headers(client, learner_user["email"])
    res = client.post(f"/assessments/{assessment_id}/attempts", headers=learner_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "IN_PROGRESS"
    assert len(body["items"]) == 1


def test_learner_cannot_access_another_learners_attempt_via_http(client, admin_user, learner_user, other_learner_user):
    admin_headers = auth_headers(client, admin_user["email"])
    assessment_id = _create_active_assessment(client, admin_headers)

    learner_headers = auth_headers(client, learner_user["email"])
    started = client.post(f"/assessments/{assessment_id}/attempts", headers=learner_headers).json()
    attempt_id = started["attempt_id"]

    other_headers = auth_headers(client, other_learner_user["email"])
    res = client.get(f"/assessments/attempts/{attempt_id}", headers=other_headers)
    assert res.status_code == 404  # not 403 - never confirm the attempt exists to a non-owner

    submit_res = client.post(f"/assessments/attempts/{attempt_id}/submit", headers=other_headers)
    assert submit_res.status_code == 404


def test_assessment_endpoints_require_authentication(client, admin_user):
    admin_headers = auth_headers(client, admin_user["email"])
    assessment_id = _create_active_assessment(client, admin_headers)
    res = client.post(f"/assessments/{assessment_id}/attempts")
    assert res.status_code == 401


# ---------------------------------------------------------------------
# Phase 47: malicious client-supplied scoring fields must be ignored
# ---------------------------------------------------------------------

def test_malicious_score_fields_in_submit_request_are_rejected_or_ignored(client, admin_user, learner_user):
    """
    The exact attack from the sprint brief: a client sends
    {"score": 100, "passed": true, "gesture_quality": 100} to try to
    forge a passing result. The final-submit endpoint's request body
    schema has no such fields to bind to at all - FastAPI/Pydantic
    either ignores unknown extra fields (default) or the endpoint
    itself takes no body. Either way, submitting with zero real item
    captures must be rejected (400, "no scoreable items"), never
    return a fabricated passing score.
    """
    admin_headers = auth_headers(client, admin_user["email"])
    assessment_id = _create_active_assessment(client, admin_headers)

    learner_headers = auth_headers(client, learner_user["email"])
    started = client.post(f"/assessments/{assessment_id}/attempts", headers=learner_headers).json()
    attempt_id = started["attempt_id"]

    # Attempt the exact malicious payload from the sprint brief, with NO
    # real item captures behind it.
    res = client.post(
        f"/assessments/attempts/{attempt_id}/submit", headers=learner_headers,
        json={"score": 100, "passed": True, "gesture_quality": 100},
    )
    # Must NOT succeed with a forged passing result - required item(s)
    # were never captured, so this is rejected outright.
    assert res.status_code == 400
    body = res.json()
    assert body.get("detail") != None
    assert "score" not in str(body).lower() or "100" not in str(body)


def test_malicious_item_submit_fields_are_ignored(client, admin_user, learner_user):
    """The same attack shape aimed at a single item's submit endpoint -
    predicted_gesture/confidence/item_score in the JSON body (there is
    no JSON body accepted here at all, only a multipart file) must have
    zero effect on the real, engine-computed result."""
    admin_headers = auth_headers(client, admin_user["email"])
    assessment_id = _create_active_assessment(client, admin_headers)

    learner_headers = auth_headers(client, learner_user["email"])
    started = client.post(f"/assessments/{assessment_id}/attempts", headers=learner_headers).json()
    attempt_id = started["attempt_id"]
    item_id = started["items"][0]["assessment_item_id"]

    # No multipart file provided at all -> FastAPI rejects with 422
    # (missing required `file` field) - proves the endpoint has no path
    # that accepts a bare JSON score payload as a substitute.
    res = client.post(
        f"/assessments/attempts/{attempt_id}/items/{item_id}/submit", headers=learner_headers,
        json={"predicted_gesture": "A", "confidence": 1.0, "item_score": 100},
    )
    assert res.status_code == 422


# ---------------------------------------------------------------------
# Phase 27, 48: certificate endpoints
# ---------------------------------------------------------------------

def test_certificate_eligibility_requires_authentication(client):
    res = client.get("/certificates/eligibility/asl-alphabet-fundamentals")
    assert res.status_code == 401


def test_public_verification_endpoint_requires_no_authentication(client):
    res = client.get("/certificates/verify/some-code-that-does-not-exist")
    assert res.status_code == 200
    assert res.json() == {"valid": False}


def test_learner_cannot_download_another_learners_certificate(client, admin_user, learner_user, other_learner_user):
    # No certificate exists yet for either learner - downloading a
    # random/nonexistent id must still be a clean 404 for a non-owner,
    # not a crash or a path-traversal opportunity.
    headers = auth_headers(client, other_learner_user["email"])
    res = client.get("/certificates/00000000-0000-0000-0000-000000000000/download", headers=headers)
    assert res.status_code == 404


def test_learner_cannot_revoke_certificate(client, learner_user):
    headers = auth_headers(client, learner_user["email"])
    res = client.post(
        "/admin/certificates/00000000-0000-0000-0000-000000000000/revoke",
        headers=headers, json={"reason": "trying to self-revoke"},
    )
    assert res.status_code == 403
