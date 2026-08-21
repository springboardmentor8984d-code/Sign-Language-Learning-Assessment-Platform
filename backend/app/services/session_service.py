"""
session_service.py
--------------------
Sprint 3: practice session lifecycle, now backed by PracticeRepository
(PostgreSQL) instead of reports/sessions.json. `num_attempts` was
never trustworthy as a stored counter (Phase 5's explicit warning) -
it's computed via PracticeRepository.count_attempts() (a real
COUNT(*) on assessment_records) every time a SessionResponse is built,
so it can never drift from reality.

"Time taken for this attempt" (used by AssessmentService) is measured
against the most recent AssessmentRecord for this session, or the
session's started_at if this is the first attempt - the same logic
Sprint 1/2 used, just sourced from the database's real timestamps
instead of an in-memory "_last_activity_time" field.

Sessions are now genuinely per-user (Phase 5/7: PracticeSession.user_id
is a required foreign key) - start_session() takes a user_id, unlike
the pre-Sprint-3 single-tenant JSON version.
"""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import AssessmentRecord, CourseModule, Lesson
from app.repositories.assessment_repository import AssessmentRepository
from app.repositories.practice_repository import PracticeRepository
from app.schemas.session import SessionResponse


class SessionNotFoundError(Exception):
    pass


class SessionService:
    def __init__(self, db: Session):
        self.db = db
        self.practice_repo = PracticeRepository(db)
        self.assessment_repo = AssessmentRepository(db)

    def start_session(self, user_id: str, lesson_id: int) -> SessionResponse:
        course_id = None
        lesson = self.db.get(Lesson, lesson_id)
        if lesson is not None:
            module = self.db.get(CourseModule, lesson.module_id)
            course_id = module.course_id if module else None

        record = self.practice_repo.create_session(user_id=user_id, lesson_id=lesson_id, course_id=course_id)
        self.db.commit()
        return self._to_response(record)

    def record_attempt(self, session_id: str, correct: bool) -> tuple[object, float]:
        """Returns (PracticeSession row, time_taken_seconds since the previous attempt/session start)."""
        record = self._require_session(session_id)

        last_attempt_time = self.db.execute(
            select(AssessmentRecord.created_at)
            .where(AssessmentRecord.session_id == session_id)
            .order_by(AssessmentRecord.created_at.desc())
            .limit(1)
        ).scalar_one_or_none()
        reference_time = last_attempt_time or record.started_at
        now = datetime.now(timezone.utc)
        if reference_time.tzinfo is None:
            reference_time = reference_time.replace(tzinfo=timezone.utc)
        time_taken_seconds = round((now - reference_time).total_seconds(), 3)
        return record, time_taken_seconds

    def get_session_accuracy(self, session_id: str) -> float:
        self._require_session(session_id)
        total = self.practice_repo.count_attempts(session_id)
        if total == 0:
            return 0.0
        correct = self.practice_repo.count_correct(session_id)
        return round(correct / total, 4)

    def end_session(self, session_id: str) -> SessionResponse:
        record = self.practice_repo.end_session(session_id)
        if record is None:
            raise SessionNotFoundError(f"Session {session_id} not found")
        self.db.commit()
        return self._to_response(record)

    def get_session(self, session_id: str) -> SessionResponse | None:
        record = self.practice_repo.get_session(session_id)
        return None if record is None else self._to_response(record)

    def _require_session(self, session_id: str):
        record = self.practice_repo.get_session(session_id)
        if record is None:
            raise SessionNotFoundError(f"Session {session_id} not found")
        return record

    def _to_response(self, record) -> SessionResponse:
        return SessionResponse(
            session_id=record.id, lesson_id=record.lesson_id,
            start_time=record.started_at, end_time=record.ended_at,
            num_attempts=self.practice_repo.count_attempts(record.id),
        )
