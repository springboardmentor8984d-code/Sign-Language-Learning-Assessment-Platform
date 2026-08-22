from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import User, UserRole
from api_schemas import CertificateOut, AssessmentScoreOut
from auth_utils import require_role
from services import course_service, certification_service

router = APIRouter(prefix="/api/v1/certification", tags=["Assessment & Certification"])


@router.post("/courses/{course_id}/take-assessment", response_model=AssessmentScoreOut)
def take_course_assessment(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.learner)),
):
    """Scores the learner across every letter in the course (all lessons
    combined). Issues a certificate automatically if they pass."""
    course = course_service.get_course(db, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    if not any(e.user_id == current_user.id for e in course.enrollments):
        raise HTTPException(status_code=403, detail="You're not enrolled in this course.")

    result = certification_service.compute_assessment_score(db, current_user.id, course)
    cert = certification_service.issue_certificate_if_passed(db, current_user.id, course)
    result["certificate_issued"] = cert is not None
    return result


@router.get("/my-certificates", response_model=list[CertificateOut])
def my_certificates(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.learner)),
):
    certs = certification_service.list_my_certificates(db, current_user.id)
    return [
        CertificateOut(
            id=c.id, course_id=c.course_id, score_percent=c.score_percent,
            issued_at=c.issued_at.isoformat(),
        )
        for c in certs
    ]
