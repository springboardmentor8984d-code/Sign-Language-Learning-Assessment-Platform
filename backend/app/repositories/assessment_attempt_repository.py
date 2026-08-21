"""
assessment_attempt_repository.py
------------------------------------
Sprint 8 / Phase 2-3, 9-10, 14-16: data access for `AssessmentAttempt`
and `AssessmentItemResult`. Ownership/state-machine/security rules
live in `FormalAssessmentService` - this repository is pure data
access, with one exception: `count_attempts_for_user` and
`get_active_attempt` exist here (not computed ad hoc in the service)
because they back real constraints (attempt-limit enforcement,
"no conflicting active attempt") that must be correct under
concurrent requests - see Phase 43.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database.models import AssessmentAttempt, AssessmentItemResult


class AssessmentAttemptRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, attempt_id: str) -> AssessmentAttempt | None:
        return self.db.execute(
            select(AssessmentAttempt)
            .options(selectinload(AssessmentAttempt.item_results))
            .where(AssessmentAttempt.id == attempt_id)
        ).scalar_one_or_none()

    def count_attempts_for_user(self, user_id: str, assessment_id: str) -> int:
        return len(self.db.execute(
            select(AssessmentAttempt.id).where(
                AssessmentAttempt.user_id == user_id, AssessmentAttempt.assessment_id == assessment_id
            )
        ).scalars().all())

    def get_active_attempt(self, user_id: str, assessment_id: str) -> AssessmentAttempt | None:
        """Phase 5: 'no conflicting active attempt' - IN_PROGRESS only;
        SUBMITTED/PASSED/FAILED/EXPIRED/CANCELLED are all terminal."""
        return self.db.execute(
            select(AssessmentAttempt).where(
                AssessmentAttempt.user_id == user_id,
                AssessmentAttempt.assessment_id == assessment_id,
                AssessmentAttempt.status == "IN_PROGRESS",
            )
        ).scalar_one_or_none()

    def list_for_user(self, user_id: str, assessment_id: str) -> list[AssessmentAttempt]:
        """Phase 14: attempt history, oldest first - historical attempts
        are never overwritten, only appended."""
        return list(self.db.execute(
            select(AssessmentAttempt)
            .where(AssessmentAttempt.user_id == user_id, AssessmentAttempt.assessment_id == assessment_id)
            .order_by(AssessmentAttempt.attempt_number.asc())
        ).scalars().all())

    def get_passing_attempt(self, user_id: str, assessment_id: str) -> AssessmentAttempt | None:
        """The most recent PASSED attempt, if any - certification eligibility source."""
        return self.db.execute(
            select(AssessmentAttempt)
            .where(
                AssessmentAttempt.user_id == user_id, AssessmentAttempt.assessment_id == assessment_id,
                AssessmentAttempt.status == "PASSED",
            )
            .order_by(AssessmentAttempt.submitted_at.desc())
        ).scalars().first()

    def create(self, **fields) -> AssessmentAttempt:
        row = AssessmentAttempt(**fields)
        self.db.add(row)
        self.db.flush()
        return row

    def get_item_result(self, attempt_id: str, assessment_item_id: int) -> AssessmentItemResult | None:
        return self.db.execute(
            select(AssessmentItemResult).where(
                AssessmentItemResult.attempt_id == attempt_id,
                AssessmentItemResult.assessment_item_id == assessment_item_id,
            )
        ).scalar_one_or_none()

    def add_item_result(self, **fields) -> AssessmentItemResult:
        row = AssessmentItemResult(**fields)
        self.db.add(row)
        self.db.flush()
        return row
