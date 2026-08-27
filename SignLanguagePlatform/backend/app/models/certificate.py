"""
Certificate model.

A Certificate is only ever created by CertificateService.issue_if_passed()
(see services/certificates/certificate_service.py) immediately after an
AssessmentAttempt is scored, and ONLY when that attempt's `passed` flag is
True. There is a unique constraint on `assessment_attempt_id` so issuance
is idempotent -- re-submitting/refreshing the same completed attempt can
never mint a second certificate for it.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _certificate_number() -> str:
    # Short, human-shareable reference id distinct from the internal uuid
    # primary key, e.g. "CERT-9F3A2E1B".
    return f"CERT-{uuid.uuid4().hex[:8].upper()}"


class Certificate(Base):
    __tablename__ = "certificates"
    __table_args__ = (UniqueConstraint("assessment_attempt_id", name="uq_certificate_per_attempt"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    certificate_number: Mapped[str] = mapped_column(
        String(20), unique=True, index=True, default=_certificate_number
    )

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    assessment_attempt_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("assessment_attempts.id"), nullable=False
    )

    # Snapshot fields so the certificate remains accurate even if the
    # learner's name changes or the source assessment is later edited/deleted.
    assessment_title: Mapped[str] = mapped_column(String(200), nullable=False)
    learner_name: Mapped[str] = mapped_column(String(120), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)

    issued_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="certificates")
    assessment_attempt = relationship("AssessmentAttempt", back_populates="certificate")
