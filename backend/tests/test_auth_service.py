import pytest
from sqlalchemy import select

from app.database.models import User
from app.services.auth_service import AuthError, AuthService


def test_register_and_authenticate_round_trip(db_session):
    auth_service = AuthService(db_session)
    user = auth_service.register("Test User", "test@example.com", "correct-password")
    assert user["email"] == "test@example.com"
    assert "password_hash" not in user  # never returned to callers

    authenticated = auth_service.authenticate("test@example.com", "correct-password")
    assert authenticated["id"] == user["id"]


def test_authenticate_rejects_wrong_password(db_session):
    auth_service = AuthService(db_session)
    auth_service.register("Test User", "test@example.com", "correct-password")
    with pytest.raises(AuthError):
        auth_service.authenticate("test@example.com", "wrong-password")


def test_register_rejects_duplicate_email(db_session):
    auth_service = AuthService(db_session)
    auth_service.register("Test User", "dup@example.com", "password123")
    with pytest.raises(AuthError):
        auth_service.register("Someone Else", "dup@example.com", "password456")


def test_email_is_unique_at_the_database_level(db_session):
    """Phase 22: the unique constraint is real, not just an application-level check."""
    auth_service = AuthService(db_session)
    auth_service.register("Test User", "dup2@example.com", "password123")
    # Bypass the application-level check to prove the DB constraint itself holds.
    duplicate = User(email="dup2@example.com", name="Someone Else", password_hash="x")
    db_session.add(duplicate)
    with pytest.raises(Exception):  # IntegrityError from the real unique constraint
        db_session.flush()
    db_session.rollback()


def test_password_is_never_stored_in_plaintext(db_session):
    auth_service = AuthService(db_session)
    auth_service.register("Test User", "test@example.com", "super-secret-password")
    user = db_session.execute(select(User).where(User.email == "test@example.com")).scalar_one()
    assert "super-secret-password" not in user.password_hash
    assert user.password_hash != "super-secret-password"


def test_create_and_decode_access_token(db_session):
    auth_service = AuthService(db_session)
    user = auth_service.register("Test User", "test@example.com", "password123")
    token = auth_service.create_access_token(user)
    payload = auth_service.decode_token(token)
    assert payload["sub"] == user["id"]
    assert payload["role"] == user["role"]
    # Sprint 4 / Phase 7: JWT claims are minimal (sub, role, iat, exp, jti) -
    # email is intentionally NOT embedded in the token; anything else a
    # route needs is fetched from the database via `sub`.
    assert "email" not in payload
    assert "password_hash" not in payload
    assert "jti" in payload


def test_decode_token_rejects_garbage_token(db_session):
    auth_service = AuthService(db_session)
    with pytest.raises(AuthError):
        auth_service.decode_token("not-a-real-token")
