"""
progress_repository.py
-------------------------
Sprint 3 / Phase 5, 10: LearnerLessonProgress data access. Only
`viewed_at`/`last_practiced_at` are stored here - everything else
(status, attempts, accuracy, best_score) is derived from
AssessmentRecord by LearningPathService, not stored redundantly.
See app/database/models.py's module docstring for the full reasoning.
"""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import LearnerLessonProgress


class ProgressRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, user_id: str, lesson_id: int) -> LearnerLessonProgress | None:
        stmt = select(LearnerLessonProgress).where(
            LearnerLessonProgress.user_id == user_id, LearnerLessonProgress.lesson_id == lesson_id
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def get_all_for_user(self, user_id: str) -> list[LearnerLessonProgress]:
        stmt = select(LearnerLessonProgress).where(LearnerLessonProgress.user_id == user_id)
        return list(self.db.execute(stmt).scalars().all())

    def _get_or_create(self, user_id: str, lesson_id: int) -> LearnerLessonProgress:
        progress = self.get(user_id, lesson_id)
        if progress is None:
            progress = LearnerLessonProgress(user_id=user_id, lesson_id=lesson_id)
            self.db.add(progress)
            self.db.flush()
        return progress

    def mark_viewed(self, user_id: str, lesson_id: int) -> LearnerLessonProgress:
        progress = self._get_or_create(user_id, lesson_id)
        if progress.viewed_at is None:  # idempotent - first view wins, matches the old JSON behavior
            progress.viewed_at = datetime.now(timezone.utc)
            self.db.flush()
        return progress

    def mark_practiced(self, user_id: str, lesson_id: int) -> LearnerLessonProgress:
        """Called inside the assessment-submission transaction (Phase 12) - every attempt updates this."""
        progress = self._get_or_create(user_id, lesson_id)
        progress.last_practiced_at = datetime.now(timezone.utc)
        self.db.flush()
        return progress
