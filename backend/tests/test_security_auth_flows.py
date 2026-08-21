"""
test_security_auth_flows.py
------------------------------
Sprint 4 / Phase 29: registration, login, JWT, refresh token lifecycle,
logout, and password change - exercised through the real HTTP API
(client fixture), not just the service layer.
"""

import time

import jwt as pyjwt
import pytest

from app.core.config import get_secret_key


def _register(client, email="new-user@test.local", password="password123", name="New User"):
    return client.post("/auth/register", json={"name": name, "email": email, "password": password})


# ---- Registration ----

def test_register_creates_learner_and_returns_tokens(client):
    res = _register(client)
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["user"]["role"] == "learner"
    assert "access_token" in body and "refresh_token" in body
    assert body["token_type"] == "bearer"
    assert body["expires_in"] > 0


def test_register_rejects_duplicate_email(client):
    _register(client, email="dupe@test.local")
    res = _register(client, email="dupe@test.local")
    assert res.status_code == 409


def test_register_rejects_weak_password(client):
    res = _register(client, email="weak@test.local", password="allletters")
    assert res.status_code == 422


# ---- Phase 30: role escalation via mass assignment ----

def test_public_registration_cannot_create_administrator(client):
    """The critical security test: submitting role=administrator at
    signup must not create an administrator. UserRegister has no `role`
    field, so FastAPI/Pydantic silently ignores the extra key entirely -
    the created user is still a learner."""
    res = client.post(
        "/auth/register",
        json={"name": "Attacker", "email": "attacker@test.local", "password": "password123", "role": "administrator"},
    )
    assert res.status_code == 201
    assert res.json()["user"]["role"] == "learner"


# ---- Login ----

def test_login_wrong_password_returns_401(client):
    _register(client, email="loginuser@test.local", password="password123")
    res = client.post("/auth/login", json={"email": "loginuser@test.local", "password": "wrong-password"})
    assert res.status_code == 401


def test_login_nonexistent_user_returns_401_generic_message(client):
    res = client.post("/auth/login", json={"email": "nobody@test.local", "password": "whatever123"})
    assert res.status_code == 401
    # Generic message - never reveals whether the account exists.
    assert "incorrect" in res.json()["detail"].lower()


def test_inactive_account_cannot_log_in(client, db_session):
    from app.repositories.user_repository import UserRepository
    from app.services.auth_service import AuthService

    auth_service = AuthService(db_session)
    user = auth_service.register("Inactive User", "inactive@test.local", "password123")
    repo = UserRepository(db_session)
    repo.update_active_status(repo.get_by_id(user["id"]), False)
    db_session.commit()

    res = client.post("/auth/login", json={"email": "inactive@test.local", "password": "password123"})
    assert res.status_code == 401


# ---- JWT tampering / expiry ----

def test_tampered_jwt_is_rejected(client):
    reg = _register(client, email="tamper@test.local")
    token = reg.json()["access_token"]
    tampered = token[:-2] + ("aa" if token[-2:] != "aa" else "bb")
    res = client.get("/auth/me", headers={"Authorization": f"Bearer {tampered}"})
    assert res.status_code == 401


def test_expired_jwt_is_rejected(client, db_session):
    from app.services.auth_service import AuthService

    auth_service = AuthService(db_session)
    user = auth_service.register("Expiring User", "expiring@test.local", "password123")
    expired_payload = {
        "sub": user["id"],
        "role": user["role"],
        "iat": int(time.time()) - 3600,
        "exp": int(time.time()) - 1800,
        "jti": "test-jti",
    }
    expired_token = pyjwt.encode(expired_payload, get_secret_key(), algorithm="HS256")
    res = client.get("/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
    assert res.status_code == 401


def test_missing_auth_header_returns_401(client):
    res = client.get("/auth/me")
    assert res.status_code == 401


# ---- /auth/me ----

def test_get_me_returns_safe_fields_only(client):
    reg = _register(client, email="me@test.local")
    token = reg.json()["access_token"]
    res = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    body = res.json()
    assert body["email"] == "me@test.local"
    assert "password_hash" not in body
    assert "password" not in body


# ---- Refresh tokens ----

def test_refresh_issues_new_tokens(client):
    reg = _register(client, email="refresher@test.local")
    refresh_token = reg.json()["refresh_token"]
    res = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert res.status_code == 200
    body = res.json()
    assert body["refresh_token"] != refresh_token
    assert body["access_token"] != reg.json()["access_token"]


def test_refresh_rotation_rejects_reuse_of_old_token(client):
    """Phase 30: a refresh token can only be used once - reusing an
    already-rotated token must fail."""
    reg = _register(client, email="rotator@test.local")
    old_refresh = reg.json()["refresh_token"]

    first = client.post("/auth/refresh", json={"refresh_token": old_refresh})
    assert first.status_code == 200

    replay = client.post("/auth/refresh", json={"refresh_token": old_refresh})
    assert replay.status_code == 401


def test_refresh_reuse_revokes_the_rotated_successor_too(client):
    """When reuse of an old (already-rotated) refresh token is detected,
    the entire session family is revoked defensively - so even the
    valid, rotated successor token stops working."""
    reg = _register(client, email="rotator2@test.local")
    old_refresh = reg.json()["refresh_token"]

    first = client.post("/auth/refresh", json={"refresh_token": old_refresh})
    new_refresh = first.json()["refresh_token"]

    # Replay the old token - triggers revoke_all_for_user.
    client.post("/auth/refresh", json={"refresh_token": old_refresh})

    # The legitimately-rotated successor should now also be rejected.
    second = client.post("/auth/refresh", json={"refresh_token": new_refresh})
    assert second.status_code == 401


def test_refresh_with_garbage_token_returns_401(client):
    res = client.post("/auth/refresh", json={"refresh_token": "not-a-real-refresh-token"})
    assert res.status_code == 401


def test_refresh_with_expired_token_returns_401(client, db_session):
    from datetime import datetime, timedelta, timezone

    from app.core.security import generate_refresh_token, hash_refresh_token
    from app.repositories.refresh_token_repository import RefreshTokenRepository
    from app.services.auth_service import AuthService

    auth_service = AuthService(db_session)
    user = auth_service.register("Expired Refresh User", "expiredrefresh@test.local", "password123")
    raw = generate_refresh_token()
    RefreshTokenRepository(db_session).create(
        user_id=user["id"], token_hash=hash_refresh_token(raw),
        expires_at=datetime.now(timezone.utc) - timedelta(days=1),
    )
    db_session.commit()

    res = client.post("/auth/refresh", json={"refresh_token": raw})
    assert res.status_code == 401


# ---- Logout ----

def test_logout_revokes_refresh_token(client):
    reg = _register(client, email="logout@test.local")
    refresh_token = reg.json()["refresh_token"]

    logout_res = client.post("/auth/logout", json={"refresh_token": refresh_token})
    assert logout_res.status_code == 204

    replay = client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert replay.status_code == 401


def test_logout_all_revokes_every_session(client):
    reg1 = _register(client, email="multisession@test.local")
    access_token = reg1.json()["access_token"]

    login2 = client.post("/auth/login", json={"email": "multisession@test.local", "password": "password123"})
    refresh2 = login2.json()["refresh_token"]

    logout_all = client.post("/auth/logout-all", headers={"Authorization": f"Bearer {access_token}"})
    assert logout_all.status_code == 204

    replay = client.post("/auth/refresh", json={"refresh_token": refresh2})
    assert replay.status_code == 401


# ---- Password change ----

def test_change_password_requires_current_password(client):
    reg = _register(client, email="changepw@test.local")
    access_token = reg.json()["access_token"]
    res = client.post(
        "/auth/change-password",
        json={"current_password": "wrong-current", "new_password": "newpassword123"},
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert res.status_code == 400


def test_change_password_success_allows_login_with_new_password(client):
    reg = _register(client, email="changepw2@test.local", password="password123")
    access_token = reg.json()["access_token"]

    res = client.post(
        "/auth/change-password",
        json={"current_password": "password123", "new_password": "newpassword456"},
        headers={"Authorization": f"Bearer {access_token}"},
    )
    assert res.status_code == 204

    old_login = client.post("/auth/login", json={"email": "changepw2@test.local", "password": "password123"})
    assert old_login.status_code == 401

    new_login = client.post("/auth/login", json={"email": "changepw2@test.local", "password": "newpassword456"})
    assert new_login.status_code == 200


def test_change_password_revokes_existing_refresh_sessions(client):
    reg = _register(client, email="changepw3@test.local", password="password123")
    access_token = reg.json()["access_token"]
    old_refresh = reg.json()["refresh_token"]

    client.post(
        "/auth/change-password",
        json={"current_password": "password123", "new_password": "newpassword456"},
        headers={"Authorization": f"Bearer {access_token}"},
    )

    replay = client.post("/auth/refresh", json={"refresh_token": old_refresh})
    assert replay.status_code == 401
