"""
assessment_repository.py
---------------------------
Sprint 3 / Phase 5, 10, 17: one row per submitted, assessed attempt -
never per raw webcam frame (see realtime_pipeline.py for the
in-memory-only live-frame path). Deliberately does NOT store landmark
vectors (Phase 5/13's explicit instruction).
"""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.models import AssessmentRecord


class AssessmentRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, **fields) -> AssessmentRecord:
        record = AssessmentRecord(**fields)
        self.db.add(record)
        self.db.flush()
        return record

    def list_all_for_user(self, user_id: str) -> list[AssessmentRecord]:
        """
        Unpaginated - used internally by dashboard/report aggregation
        (ProgressService), which needs the full history to compute
        accuracy/streak/trend. Still a single indexed query (Phase 18),
        not a loop issuing one query per row. The public-facing history
        endpoint uses list_for_user() (paginated) instead of this.
        """
        stmt = (
            select(AssessmentRecord)
            .where(AssessmentRecord.user_id == user_id)
            .order_by(AssessmentRecord.created_at)
        )
        return list(self.db.execute(stmt).scalars().all())

    def list_for_user(self, user_id: str, *, limit: int = 20, offset: int = 0) -> list[AssessmentRecord]:
        """Phase 17: simple limit/offset pagination - assessment history can grow large."""
        stmt = (
            select(AssessmentRecord)
            .where(AssessmentRecord.user_id == user_id)
            .order_by(AssessmentRecord.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.execute(stmt).scalars().all())

    def count_for_user(self, user_id: str) -> int:
        stmt = select(func.count(AssessmentRecord.id)).where(AssessmentRecord.user_id == user_id)
        return self.db.execute(stmt).scalar_one()

    def list_for_lesson(self, user_id: str, lesson_id: int) -> list[AssessmentRecord]:
        stmt = (
            select(AssessmentRecord)
            .where(AssessmentRecord.user_id == user_id, AssessmentRecord.lesson_id == lesson_id)
            .order_by(AssessmentRecord.created_at)
        )
        return list(self.db.execute(stmt).scalars().all())

    def get_sign_accuracy(self, user_id: str, expected_gesture: str) -> float:
        total_stmt = select(func.count(AssessmentRecord.id)).where(
            AssessmentRecord.user_id == user_id, AssessmentRecord.expected_gesture == expected_gesture
        )
        total = self.db.execute(total_stmt).scalar_one()
        if total == 0:
            return 0.0
        correct_stmt = select(func.count(AssessmentRecord.id)).where(
            AssessmentRecord.user_id == user_id,
            AssessmentRecord.expected_gesture == expected_gesture,
            AssessmentRecord.is_correct.is_(True),
        )
        correct = self.db.execute(correct_stmt).scalar_one()
        return round(correct / total, 4)
