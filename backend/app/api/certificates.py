"""
certificates.py (API router)
--------------------------------
Sprint 8 / Phase 17, 21, 27-28, 31, 36: learner certificate endpoints
plus the PUBLIC (unauthenticated) verification endpoint.
"""

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories.audit_log_repository import AuditLogRepository
from app.services.auth_dependency import get_current_active_user
from app.services.certificate_pdf import generate_certificate_pdf, read_certificate_pdf
from app.services.certification_service import CertificationError, CertificationService

router = APIRouter(tags=["certificates"])


def _raise(e: CertificationError):
    raise HTTPException(status_code=e.status_code, detail=str(e))


@router.get("/certificates/eligibility/{course_id}")
def check_eligibility(course_id: str, db: Session = Depends(get_db), current_user: dict = Depends(get_current_active_user)):
    """Phase 17, 35: explainable eligibility for the CURRENT learner and
    the given course - never accepts a course/eligibility claim from
    the client, always recomputed server-side."""
    return CertificationService(db).check_eligibility(current_user["id"], course_id)


@router.post("/certificates/issue/{course_id}", status_code=201)
def issue_certificate(course_id: str, db: Session = Depends(get_db), current_user: dict = Depends(get_current_active_user)):
    """Phase 21: idempotent - repeated calls after the first return the
    same certificate rather than minting duplicates."""
    service = CertificationService(db)
    try:
        certificate = service.issue_certificate(current_user["id"], course_id)
    except CertificationError as e:
        _raise(e)
    AuditLogRepository(db).record(
        actor_user_id=current_user["id"], action="CERTIFICATE_ISSUED", resource_type="certificate",
        resource_id=certificate["id"], metadata={"course_id": course_id, "certificate_number": certificate["certificate_number"]},
    )
    db.commit()
    return certificate


@router.get("/certificates/me")
def list_my_certificates(db: Session = Depends(get_db), current_user: dict = Depends(get_current_active_user)):
    """Phase 36: My Certificates page data."""
    return {"certificates": CertificationService(db).list_for_user(current_user["id"])}


@router.get("/certificates/{certificate_id}/download")
def download_certificate(certificate_id: str, db: Session = Depends(get_db), current_user: dict = Depends(get_current_active_user)):
    """Phase 31: learner can only download their OWN certificate PDF -
    ownership enforced via get_owned() (404 for someone else's)."""
    service = CertificationService(db)
    try:
        certificate = service.get_owned(current_user["id"], certificate_id)
    except CertificationError as e:
        _raise(e)

    pdf_bytes = read_certificate_pdf(certificate.id)
    if pdf_bytes is None:
        # The database row is the source of truth for a certificate, not
        # the PDF file on disk - if the file is missing (storage was
        # cleared, moved, or this is the first download after a
        # certificate_pdf.py template change) we regenerate it from the
        # certificate's own stored data instead of 404ing on an
        # otherwise perfectly valid, active certificate.
        pdf_path = generate_certificate_pdf(
            certificate_id=certificate.id,
            certificate_number=certificate.certificate_number,
            verification_code=certificate.verification_code,
            learner_name=certificate.user.name,
            course_title=certificate.course.title if certificate.course else certificate.course_id,
            issued_at=certificate.issued_at,
            performance_score=certificate.performance_score,
        )
        certificate.pdf_path = str(pdf_path)
        db.commit()
        pdf_bytes = read_certificate_pdf(certificate.id)
        if pdf_bytes is None:
            raise HTTPException(status_code=500, detail="Certificate PDF could not be generated.")

    return Response(
        content=pdf_bytes, media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{certificate.certificate_number}.pdf"'},
    )


@router.get("/certificates/verify/{verification_code}")
def verify_certificate(verification_code: str, db: Session = Depends(get_db)):
    """
    Phase 27-29: PUBLIC, no authentication required by design. Returns
    only the safe fields documented in docs/certification.md
    §Verification API - never email, user id, or raw assessment data.
    """
    return CertificationService(db).verify(verification_code)