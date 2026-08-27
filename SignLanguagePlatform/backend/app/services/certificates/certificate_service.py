"""
CertificateService -- issues a Certificate for a passed AssessmentAttempt.

Hard rules (mentor requirement #24, enforced here, not just in the UI):
  - A certificate is issued if and only if `attempt.passed is True`.
  - Issuance is idempotent: a `UniqueConstraint` on
    `assessment_attempt_id` (see models/certificate.py) means calling
    `issue_if_passed()` twice for the same attempt returns the SAME
    certificate the second time rather than creating a duplicate.
"""

from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.assessment_entities import AssessmentAttempt
from app.models.certificate import Certificate


class CertificateService:
    def issue_if_passed(self, db: Session, attempt: AssessmentAttempt) -> Certificate | None:
        if not attempt.passed:
            return None

        existing = (
            db.query(Certificate).filter(Certificate.assessment_attempt_id == attempt.id).first()
        )
        if existing is not None:
            return existing

        certificate = Certificate(
            user_id=attempt.user_id,
            assessment_attempt_id=attempt.id,
            assessment_title=attempt.assessment.title,
            learner_name=attempt.user.full_name,
            score=attempt.score or 0.0,
        )
        db.add(certificate)
        try:
            db.commit()
        except IntegrityError:
            # A concurrent request already issued one for this attempt --
            # idempotency guaranteed by the DB constraint, not just this
            # code path. Roll back and return the row that won the race.
            db.rollback()
            return (
                db.query(Certificate).filter(Certificate.assessment_attempt_id == attempt.id).first()
            )
        db.refresh(certificate)
        return certificate

    def list_for_user(self, db: Session, user_id: str) -> list[Certificate]:
        return (
            db.query(Certificate)
            .filter(Certificate.user_id == user_id)
            .order_by(Certificate.issued_at.desc())
            .all()
        )

    def get_owned(self, db: Session, user_id: str, certificate_id: str) -> Certificate | None:
        """Ownership-enforced lookup -- a learner can only fetch their own
        certificate by id, never another user's (mentor requirement #16)."""
        return (
            db.query(Certificate)
            .filter(Certificate.id == certificate_id, Certificate.user_id == user_id)
            .first()
        )
