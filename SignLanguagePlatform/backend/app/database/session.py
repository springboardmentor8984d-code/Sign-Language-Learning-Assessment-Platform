"""
Database engine + session factory.

Works against SQLite out of the box (zero setup for local dev) and against
PostgreSQL in staging/production purely by changing `DATABASE_URL` -- no
code changes required anywhere else in the app.
"""

from __future__ import annotations

from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

_connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=_connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a DB session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all tables that don't exist yet, then run lightweight
    additive migrations for existing tables. Call once at startup."""
    # Import models here (not at module load time) so they register with
    # Base.metadata before create_all() runs, without causing circular imports.
    from app.models import (  # noqa: F401
        assessment_entities,
        attempt,
        certificate,
        course_content,
        practice_session,
        trainer_note,
        user,
    )
    from app.database.base import Base

    Base.metadata.create_all(bind=engine)
    _run_lightweight_migrations()


# Columns added after the original schema. `Base.metadata.create_all()`
# only creates tables that don't exist yet -- it will NOT add new columns
# to a pre-existing table from an earlier install. This keeps older
# installs (with real historical data) working without requiring a full
# migrations framework: we detect which of these columns are already
# present per-table and ALTER TABLE ADD COLUMN for whichever are missing,
# using NULL/sane defaults so existing rows are never overwritten or
# fabricated.
_ADDITIVE_COLUMNS_BY_TABLE = {
    "attempts": [
        ("source", "VARCHAR(20) DEFAULT 'manual'"),
        ("completion_time", "FLOAT"),
        ("unstable_frame_count", "INTEGER"),
        ("invalid_frame_count", "INTEGER"),
        ("gesture_stability_score", "FLOAT"),
        ("hand_shape_score", "FLOAT"),
        ("overall_assessment_score", "FLOAT"),
        ("stable_confidence", "FLOAT"),
        ("feedback_json", "TEXT"),
    ],
    "users": [
        # Existing accounts backfill to "learner" -- never silently
        # promoted to admin by a schema migration.
        ("role", "VARCHAR(20) DEFAULT 'learner'"),
    ],
}


def _run_lightweight_migrations() -> None:
    """Additive-only schema migration: add any missing columns listed in
    `_ADDITIVE_COLUMNS_BY_TABLE`. Never drops or renames a column, never
    touches existing row data. Safe to call on every startup -- columns
    that already exist are skipped."""
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())

    with engine.begin() as conn:
        for table_name, additive_columns in _ADDITIVE_COLUMNS_BY_TABLE.items():
            if table_name not in existing_tables:
                continue  # brand-new DB, create_all() already made the up-to-date table
            existing_columns = {col["name"] for col in inspector.get_columns(table_name)}
            for column_name, column_type in additive_columns:
                if column_name in existing_columns:
                    continue
                conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}"))
