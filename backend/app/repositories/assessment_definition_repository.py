"""
assessment_definition_repository.py
--------------------------------------
Sprint 8 / Phase 2, 4, 37-38: data access for `AssessmentDefinition`
and `AssessmentItem`. All admin-authorization and immutability rules
live in the service layer (`FormalAssessmentAdminService`) - this
repository is pure data access.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database.models import AssessmentAttempt, AssessmentDefinition, AssessmentItem


class AssessmentDefinitionRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, assessment_id: str) -> AssessmentDefinition | None:
        return self.db.execute(
            select(AssessmentDefinition)
            .options(selectinload(AssessmentDefinition.items))
            .where(AssessmentDefinition.id == assessment_id)
        ).scalar_one_or_none()

    def list_for_course(self, course_id: str, *, active_only: bool = False) -> list[AssessmentDefinition]:
        stmt = select(AssessmentDefinition).where(AssessmentDefinition.course_id == course_id)
        if active_only:
            stmt = stmt.where(AssessmentDefinition.is_active.is_(True))
        return list(self.db.execute(stmt.order_by(AssessmentDefinition.created_at.desc())).scalars().all())

    def list_all(self, *, page: int = 1, page_size: int = 20) -> tuple[list[AssessmentDefinition], int]:
        page = max(page, 1)
        page_size = max(1, min(page_size, 100))
        total = self.db.execute(select(AssessmentDefinition)).scalars().all()
        rows = self.db.execute(
            select(AssessmentDefinition)
            .order_by(AssessmentDefinition.created_at.desc())
            .offset((page - 1) * page_size).limit(page_size)
        ).scalars().all()
        return list(rows), len(total)

    def create(self, **fields) -> AssessmentDefinition:
        row = AssessmentDefinition(**fields)
        self.db.add(row)
        self.db.flush()
        return row

    def has_attempts(self, assessment_id: str) -> bool:
        """Phase 38: an assessment with ANY historical attempt is
        immutable on its scoring-relevant fields - checked before every
        edit that would change item weights/passing_score/items."""
        return self.db.execute(
            select(AssessmentAttempt.id).where(AssessmentAttempt.assessment_id == assessment_id).limit(1)
        ).scalar_one_or_none() is not None

    def add_item(self, **fields) -> AssessmentItem:
        row = AssessmentItem(**fields)
        self.db.add(row)
        self.db.flush()
        return row

    def get_item(self, item_id: int) -> AssessmentItem | None:
        return self.db.get(AssessmentItem, item_id)

    def delete_item(self, item: AssessmentItem) -> None:
        self.db.delete(item)
        self.db.flush()
