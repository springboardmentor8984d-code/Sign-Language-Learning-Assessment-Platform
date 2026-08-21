"""
session.py
------------
Sprint 3 / Phase 2 & 4: synchronous SQLAlchemy engine and session
factory - see docs/database_architecture.md for why synchronous (not
async) SQLAlchemy was chosen.

Import get_db as a FastAPI dependency:

    @router.get("/lessons")
    def get_lessons(db: Session = Depends(get_db)):
        ...

get_db() yields one Session per request and always closes it, even if
the route raises - this is the standard FastAPI+SQLAlchemy pattern.
"""

import logging
from contextlib import contextmanager

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_database_url, settings

logger = logging.getLogger(__name__)

engine = create_engine(
    get_database_url(),
    echo=settings.DATABASE_ECHO,
    pool_pre_ping=True,  # detects a dropped connection before using it, instead of failing mid-request
    future=True,
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


def get_db():
    """FastAPI dependency - one Session per request, always closed afterward."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def session_scope():
    """
    For code that isn't inside a FastAPI request (scripts, tests) but
    still wants the same open/commit-or-rollback/close pattern. Routes
    should prefer the get_db() dependency instead - this is for
    scripts/seed_courses.py, scripts/migrate_legacy_data.py, and tests.
    """
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def check_database_connection() -> bool:
    """
    Phase 19: cheap, safe connectivity check for GET /ready - runs
    `SELECT 1`, not a real query against application tables, so it
    can't be expensive even if a table is huge or locked.
    """
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        logger.warning("Database readiness check failed: %s", e)
        return False
