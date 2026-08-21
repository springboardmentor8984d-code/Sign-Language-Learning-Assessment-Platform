"""
notes_repository.py
----------------------
Sprint 7 / Phase 13: LearnerStaffNote data access. Authorization
("is this staff member allowed to write/read a note about this
learner") is enforced by the API layer (reusing
`require_staff_access_to_learner` - see app/api/staff.py) BEFORE these
methods are ever called; this repository trusts its caller, exactly
like every other repository in this codebase (see
app/repositories/assignment_repository.py's own convention).
"""

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.database.models import LearnerStaffNote


class NotesRepository:
    def __init__(self, db):
        self.db = db

    def create(self, *, learner_id: str, author_id: str, author_role: str, note: str) -> LearnerStaffNote:
        row = LearnerStaffNote(learner_id=learner_id, author_id=author_id, author_role=author_role, note=note)
        self.db.add(row)
        self.db.flush()
        return row

    def list_for_learner(self, learner_id: str) -> list[LearnerStaffNote]:
        stmt = (
            select(LearnerStaffNote)
            .where(LearnerStaffNote.learner_id == learner_id)
            .options(selectinload(LearnerStaffNote.author))
            .order_by(LearnerStaffNote.created_at.desc())
        )
        return list(self.db.execute(stmt).scalars().all())
