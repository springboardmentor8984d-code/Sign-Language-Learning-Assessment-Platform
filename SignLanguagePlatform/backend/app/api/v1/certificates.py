"""
Certificate endpoints -- strictly scoped to the authenticated user
(mentor requirement #16: "a learner must NEVER be able to request another
user's data by modifying an ID"). `CertificateService.get_owned()` filters
by `user_id` server-side, so passing another user's certificate id simply
returns 404, not their certificate.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.services.certificates.certificate_service import CertificateService

router = APIRouter(prefix="/api/v1/certificates", tags=["Certificates"])
certificate_service = CertificateService()


def _serialize(cert) -> dict:
    return {
        "id": cert.id,
        "certificate_number": cert.certificate_number,
        "assessment_title": cert.assessment_title,
        "learner_name": cert.learner_name,
        "score": cert.score,
        "issued_at": cert.issued_at.isoformat(),
        "assessment_attempt_id": cert.assessment_attempt_id,
    }


@router.get("")
async def list_my_certificates(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[dict]:
    certs = certificate_service.list_for_user(db, current_user.id)
    return [_serialize(c) for c in certs]


@router.get("/{certificate_id}")
async def get_certificate(
    certificate_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> dict:
    cert = certificate_service.get_owned(db, current_user.id, certificate_id)
    if cert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Certificate not found.")
    return _serialize(cert)
