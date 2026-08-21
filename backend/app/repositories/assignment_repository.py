"""
assignment_repository.py
---------------------------
Sprint 4 / Phases 17-18: all direct database access for
`StaffLearnerAssignment` rows - the table that scopes an Instructor or
Accessibility Trainer to only their assigned learners (Phase 17's
explicit requirement: "do NOT allow every instructor to automatically
access every learner").
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import StaffLearnerAssignment


class AssignmentRepository:
    def __init__(self, db: Session):
        self.db = db

    def is_assigned(self, staff_user_id: str, learner_user_id: str) -> bool:
        row = self.db.execute(
            select(StaffLearnerAssignment).where(
                StaffLearnerAssignment.staff_user_id == staff_user_id,
                StaffLearnerAssignment.learner_user_id == learner_user_id,
                StaffLearnerAssignment.is_active.is_(True),
            )
        ).scalar_one_or_none()
        return row is not None

    def list_learners_for_staff(self, staff_user_id: str) -> list[str]:
        rows = self.db.execute(
            select(StaffLearnerAssignment.learner_user_id).where(
                StaffLearnerAssignment.staff_user_id == staff_user_id,
                StaffLearnerAssignment.is_active.is_(True),
            )
        ).scalars().all()
        return list(rows)

    def create(self, *, staff_user_id: str, learner_user_id: str) -> StaffLearnerAssignment:
        existing = self.db.execute(
            select(StaffLearnerAssignment).where(
                StaffLearnerAssignment.staff_user_id == staff_user_id,
                StaffLearnerAssignment.learner_user_id == learner_user_id,
            )
        ).scalar_one_or_none()
        if existing is not None:
            existing.is_active = True
            self.db.flush()
            return existing

        row = StaffLearnerAssignment(staff_user_id=staff_user_id, learner_user_id=learner_user_id)
        self.db.add(row)
        self.db.flush()
        return row

    def deactivate(self, staff_user_id: str, learner_user_id: str) -> bool:
        row = self.db.execute(
            select(StaffLearnerAssignment).where(
                StaffLearnerAssignment.staff_user_id == staff_user_id,
                StaffLearnerAssignment.learner_user_id == learner_user_id,
            )
        ).scalar_one_or_none()
        if row is None:
            return False
        row.is_active = False
        self.db.flush()
        return True
