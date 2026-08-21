"""
practice_repository.py
-------------------------
Sprint 3 / Phase 10 & 13: practice session lifecycle only - start and
end. The high-frequency live-frame endpoint never touches this
repository (or the database at all) - see
app/ai/ml/inference/realtime_pipeline.py, whose per-frame temporal
stability state stays entirely in memory, keyed by session_id.
"""

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.models import AssessmentRecord, PracticeSession, SessionStatus


class PracticeRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_session(self, *, user_id: str, lesson_id: int, course_id: str | None) -> PracticeSession:
        session = PracticeSession(user_id=user_id, lesson_id=lesson_id, course_id=course_id)
        self.db.add(session)
        self.db.flush()
        return session

    def get_session(self, session_id: str) -> PracticeSession | None:
        return self.db.get(PracticeSession, session_id)

    def end_session(self, session_id: str) -> PracticeSession | None:
        session = self.get_session(session_id)
        if session is None:
            return None
        session.status = SessionStatus.completed
        session.ended_at = datetime.now(timezone.utc)
        self.db.flush()
        return session

    def count_attempts(self, session_id: str) -> int:
        """Phase 5: attempt_count is never stored - always the real COUNT."""
        stmt = select(func.count(AssessmentRecord.id)).where(AssessmentRecord.session_id == session_id)
        return self.db.execute(stmt).scalar_one()

    def count_correct(self, session_id: str) -> int:
        stmt = select(func.count(AssessmentRecord.id)).where(
            AssessmentRecord.session_id == session_id, AssessmentRecord.is_correct.is_(True)
        )
        return self.db.execute(stmt).scalar_one()
