"""
conftest.py
-------------
Shared fixtures.

Two isolation strategies are used, deliberately kept separate:

  - File-backed legacy fixtures (tmp_path-based) - kept only for any
    remaining JSON-file code paths; most were replaced by DB-backed
    equivalents in Sprint 3.
  - `db_session` (Phase 21): every test that touches the database gets
    its own SQLAlchemy connection wrapped in an outer transaction that
    is ALWAYS rolled back at teardown, regardless of what the test
    code commits/flushes internally. This is the standard SQLAlchemy
    test-isolation pattern - it means tests never leave rows behind
    and never see another test's data, without needing to
    TRUNCATE TABLE between every single test.

Tests run against `signpath_test` (SPRINT3_TEST_DATABASE_URL, or the
default below) - NEVER the real `signpath_dev` development database.
See docs/database_migration_guide.md for how to create it.
"""

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

TEST_DATABASE_URL = os.environ.get(
    "SPRINT3_TEST_DATABASE_URL",
    "postgresql+psycopg://signpath:signpath_dev_pw@localhost:5432/signpath_test",
)


@pytest.fixture(scope="session")
def db_engine():
    from sqlalchemy import create_engine
    engine = create_engine(TEST_DATABASE_URL, future=True)
    yield engine
    engine.dispose()


@pytest.fixture
def db_session(db_engine):
    """
    One connection + outer transaction per test, rolled back at the
    end no matter what - the standard SQLAlchemy join-a-transaction
    test pattern. Application code calling db.commit() inside this
    fixture actually only flushes to the outer (uncommitted) transaction,
    thanks to begin_nested()/SAVEPOINT below.
    """
    from sqlalchemy.orm import sessionmaker

    connection = db_engine.connect()
    outer_transaction = connection.begin()
    SessionLocal = sessionmaker(bind=connection, future=True)
    session = SessionLocal()
    session.begin_nested()  # SAVEPOINT - lets application-level commit() calls not end the outer transaction

    @__import__("sqlalchemy").event.listens_for(session, "after_transaction_end")
    def _restart_savepoint(sess, transaction):
        if transaction.nested and not transaction._parent.nested:
            sess.begin_nested()

    try:
        yield session
    finally:
        session.close()
        if outer_transaction.is_active:
            outer_transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session):
    """
    A TestClient wired to the SAME rolled-back-at-teardown db_session
    as everything else in the test, via a FastAPI dependency override -
    this is what stopped Sprint 2's tests from writing real data
    through the shared `app` object (see the Sprint 2 final report).
    """
    from fastapi.testclient import TestClient
    from app.database.session import get_db
    from app.main import app

    app.dependency_overrides[get_db] = lambda: db_session
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def test_user(db_session):
    """A real, committed-within-the-test-transaction User row, for tests
    that need a valid user_id foreign key (practice sessions, assessments,
    progress) without going through the HTTP registration flow."""
    from app.repositories.user_repository import UserRepository
    from app.services.auth_service import AuthService

    auth_service = AuthService(db_session)
    return auth_service.register("Test User", "fixture-user@test.local", "testpass123")


def _make_user_with_role(db_session, email: str, role: str) -> dict:
    """Sprint 4: creates a user with a specific role directly through
    AuthService (bypassing the public API, which can never create
    anything but a learner - see UserRegister's schema). Used only by
    test fixtures, never reachable from an HTTP request."""
    from app.services.auth_service import AuthService

    auth_service = AuthService(db_session)
    return auth_service.register("Fixture User", email, "testpass123", role=role)


@pytest.fixture
def learner_user(db_session):
    return _make_user_with_role(db_session, "fixture-learner@test.local", "learner")


@pytest.fixture
def other_learner_user(db_session):
    return _make_user_with_role(db_session, "fixture-other-learner@test.local", "learner")


@pytest.fixture
def instructor_user(db_session):
    return _make_user_with_role(db_session, "fixture-instructor@test.local", "instructor")


@pytest.fixture
def trainer_user(db_session):
    return _make_user_with_role(db_session, "fixture-trainer@test.local", "accessibility_trainer")


@pytest.fixture
def admin_user(db_session):
    return _make_user_with_role(db_session, "fixture-admin@test.local", "administrator")


def auth_headers(client, email: str, password: str = "testpass123") -> dict:
    """Logs in via the real HTTP endpoint and returns a ready-to-use
    Authorization header - exercises the actual login+JWT path rather
    than hand-building a token."""
    res = client.post("/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
