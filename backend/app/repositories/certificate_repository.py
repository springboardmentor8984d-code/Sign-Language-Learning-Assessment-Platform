"""
certificate_repository.py
----------------------------
Sprint 8 / Phase 19-21, 27-30: data access for `Certificate`. Pure data
access - eligibility, number/code generation, and PDF orchestration
live in `CertificationService`.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database.models import Certificate


class CertificateRepository:
    def __init__(self, db: Session):
        self.db = db

    def get(self, certificate_id: str) -> Certificate | None:
        return self.db.get(Certificate, certificate_id)

    def get_by_verification_code(self, verification_code: str) -> Certificate | None:
        return self.db.execute(
            select(Certificate)
            .options(selectinload(Certificate.user), selectinload(Certificate.course))
            .where(Certificate.verification_code == verification_code)
        ).scalar_one_or_none()

    def get_active_for_user_course(self, user_id: str, course_id: str) -> Certificate | None:
        """Phase 21: idempotency check - does the learner already have an
        ACTIVE certificate for this course, regardless of which attempt
        earned it? If so, issuance returns that one rather than minting
        a new one."""
        return self.db.execute(
            select(Certificate).where(
                Certificate.user_id == user_id, Certificate.course_id == course_id, Certificate.status == "ACTIVE",
            )
        ).scalar_one_or_none()

    def get_for_attempt(self, user_id: str, course_id: str, assessment_attempt_id: str) -> Certificate | None:
        """The DB-constraint-backed idempotency key (Phase 41, 43) - a
        second issuance request for the SAME passing attempt always
        finds this row rather than violating the unique constraint."""
        return self.db.execute(
            select(Certificate).where(
                Certificate.user_id == user_id, Certificate.course_id == course_id,
                Certificate.assessment_attempt_id == assessment_attempt_id,
            )
        ).scalar_one_or_none()

    def list_for_user(self, user_id: str) -> list[Certificate]:
        return list(self.db.execute(
            select(Certificate)
            .options(selectinload(Certificate.course))
            .where(Certificate.user_id == user_id)
            .order_by(Certificate.issued_at.desc())
        ).scalars().all())

    def certificate_number_exists(self, certificate_number: str) -> bool:
        return self.db.execute(
            select(Certificate.id).where(Certificate.certificate_number == certificate_number)
        ).scalar_one_or_none() is not None

    def verification_code_exists(self, verification_code: str) -> bool:
        return self.db.execute(
            select(Certificate.id).where(Certificate.verification_code == verification_code)
        ).scalar_one_or_none() is not None

    def create(self, **fields) -> Certificate:
        row = Certificate(**fields)
        self.db.add(row)
        self.db.flush()
        return row

    def list_all(self, *, page: int = 1, page_size: int = 20, status: str | None = None) -> tuple[list[Certificate], int]:
        page, page_size = max(page, 1), max(1, min(page_size, 100))
        stmt = select(Certificate).options(selectinload(Certificate.user), selectinload(Certificate.course))
        if status:
            stmt = stmt.where(Certificate.status == status)
        total = len(self.db.execute(stmt).scalars().all())
        rows = self.db.execute(
            stmt.order_by(Certificate.issued_at.desc()).offset((page - 1) * page_size).limit(page_size)
        ).scalars().all()
        return list(rows), total
