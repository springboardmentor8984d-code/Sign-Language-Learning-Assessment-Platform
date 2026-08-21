"""
migrate_legacy_data.py
------------------------
Sprint 3 / Phase 14: migrates the pre-Sprint-3 JSON files
(reports/users.json, reports/sessions.json, reports/attempts_log.json,
reports/lesson_views.json) into PostgreSQL.

Idempotent: matched on natural keys (user email; session id preserved
as the PracticeSession primary key; one AssessmentRecord per JSON
attempt, matched by session_id+created_at+expected_gesture to avoid
duplicate inserts on a second run). Running this twice does not
duplicate data.

Does NOT delete or modify the original JSON files - they're left in
place as a pre-migration backup (Phase 0's explicit instruction).

Requires scripts/seed_courses.py to have already been run (attempts
reference lesson_id foreign keys that must already exist).

Usage:
    cd backend
    python scripts/seed_courses.py        # if not already done
    python scripts/migrate_legacy_data.py
"""

import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select  # noqa: E402

from app.database.models import AssessmentRecord, PracticeSession, SessionStatus, User, UserRole  # noqa: E402
from app.database.session import session_scope  # noqa: E402

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_USERS_JSON = _PROJECT_ROOT / "reports" / "users.json"
_SESSIONS_JSON = _PROJECT_ROOT / "reports" / "sessions.json"
_ATTEMPTS_JSON = _PROJECT_ROOT / "reports" / "attempts_log.json"
_VIEWS_JSON = _PROJECT_ROOT / "reports" / "lesson_views.json"


def _load_json(path: Path, default):
    if not path.exists():
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _parse_ts(value: str | None):
    if not value:
        return None
    dt = datetime.fromisoformat(value)
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def migrate_users(db) -> dict[str, str]:
    """Returns {legacy_user_id: db_user_id} - legacy JSON had no real auth
    concept of 'the current user' (single-tenant), so migrated users keep
    their original id/password_hash/email exactly, just moved to Postgres."""
    legacy_users = _load_json(_USERS_JSON, [])
    id_map = {}
    migrated = 0
    for u in legacy_users:
        existing = db.execute(select(User).where(User.email == u["email"])).scalar_one_or_none()
        if existing is not None:
            id_map[u["id"]] = existing.id
            continue
        new_user = User(
            id=u["id"], email=u["email"], name=u["name"], password_hash=u["password_hash"],
            role=UserRole(u.get("role", "learner")),
        )
        db.add(new_user)
        db.flush()
        id_map[u["id"]] = new_user.id
        migrated += 1
    return id_map, migrated


def migrate_sessions(db, fallback_user_id: str | None) -> int:
    """
    Legacy sessions.json had no user_id at all (Sprint 1/2 were
    single-tenant) - migrated sessions are attributed to the first
    migrated user (or `fallback_user_id` if given), since PracticeSession.user_id
    is now a required foreign key. This is a real, documented limitation
    of migrating pre-multi-tenant data - see docs/database_migration_guide.md.
    """
    legacy_sessions = _load_json(_SESSIONS_JSON, {})
    migrated = 0
    for session_id, s in legacy_sessions.items():
        existing = db.get(PracticeSession, session_id)
        if existing is not None:
            continue
        if fallback_user_id is None:
            continue  # nothing to attribute orphaned legacy sessions to - skip rather than guess
        record = PracticeSession(
            id=session_id, user_id=fallback_user_id, lesson_id=s["lesson_id"],
            started_at=_parse_ts(s["start_time"]), ended_at=_parse_ts(s.get("end_time")),
            status=SessionStatus.completed if s.get("end_time") else SessionStatus.active,
        )
        db.add(record)
        migrated += 1
    db.flush()
    return migrated


def migrate_attempts(db, fallback_user_id: str | None) -> int:
    legacy_attempts = _load_json(_ATTEMPTS_JSON, [])
    if not legacy_attempts:
        return 0

    existing_keys = {
        (r.session_id, r.created_at.isoformat(), r.expected_gesture)
        for r in db.execute(select(AssessmentRecord)).scalars().all()
    }

    migrated = 0
    for a in legacy_attempts:
        session_id = a.get("session_id")
        if session_id is None or db.get(PracticeSession, session_id) is None:
            continue  # attempt references a session that wasn't migrated (no fallback user) - skip, don't guess
        created_at = _parse_ts(a["timestamp"])
        key = (session_id, created_at.isoformat(), a["expected_sign"])
        if key in existing_keys:
            continue

        session = db.get(PracticeSession, session_id)
        record = AssessmentRecord(
            session_id=session_id, user_id=session.user_id, lesson_id=a["lesson_id"],
            expected_gesture=a["expected_sign"], predicted_gesture=a.get("predicted_sign"),
            is_correct=a["correct"], confidence=a.get("confidence"),
            inference_time_ms=a.get("inference_time_ms"),
            time_taken_ms=(a["time_taken_seconds"] * 1000) if a.get("time_taken_seconds") is not None else None,
            stability_score=a.get("gesture_stability_score"), unstable_frame_count=a.get("unstable_frames"),
            overall_score=a.get("overall_assessment_score"), feedback=a.get("feedback", []),
            created_at=created_at,
        )
        db.add(record)
        migrated += 1
    db.flush()
    return migrated


def migrate_views(db, fallback_user_id: str | None) -> int:
    from app.repositories.progress_repository import ProgressRepository
    legacy_views = _load_json(_VIEWS_JSON, [])
    if not legacy_views or fallback_user_id is None:
        return 0
    repo = ProgressRepository(db)
    migrated = 0
    for lesson_id in legacy_views:
        progress = repo.get(fallback_user_id, lesson_id)
        if progress is None or progress.viewed_at is None:
            repo.mark_viewed(fallback_user_id, lesson_id)
            migrated += 1
    return migrated


def main():
    with session_scope() as db:
        id_map, users_migrated = migrate_users(db)
        fallback_user_id = next(iter(id_map.values()), None)
        sessions_migrated = migrate_sessions(db, fallback_user_id)
        attempts_migrated = migrate_attempts(db, fallback_user_id)
        views_migrated = migrate_views(db, fallback_user_id)

    print(f"Migrated {users_migrated} users, {sessions_migrated} sessions, "
          f"{attempts_migrated} assessment records, {views_migrated} lesson views.")
    print("Original JSON files were NOT modified or deleted (left in place as a backup).")


if __name__ == "__main__":
    main()
