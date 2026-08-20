from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from backend.app.database.session import get_db
from backend.app.core.dependencies import get_current_user
from backend.app.core.roles import require_any_role
from backend.app.models.user import User
from backend.app.models.course import Course
from backend.app.models.course_lesson import CourseLesson
from backend.app.models.course_module import CourseModule
from backend.app.models.lesson_completion import LessonCompletion
from backend.app.models.course_assessment import CourseAssessment
from backend.app.models.assessment_attempt import AssessmentAttempt
from backend.app.models.certificate import Certificate
from backend.app.models.certificate_template import CertificateTemplate
from backend.app.services.certificate_service import CertificateService

router = APIRouter(
    prefix="/certificates",
    tags=["Certificates"]
)

cert_service = CertificateService()


class CertificateTemplateSchema(BaseModel):
    course_id: Optional[int] = None
    title: str = "Certificate of Completion"
    subtitle: str = "Sign Language Learning & Assessment Platform"
    statement_text: str = "This certificate is proudly presented to"
    cert_level: str = "BEGINNER"
    layout_style: str = "CLASSIC_ACADEMIC"
    trainer_name: Optional[str] = None
    trainer_title: str = "Lead ASL Instructor / Trainer"
    admin_name: Optional[str] = None
    admin_title: str = "Platform Administrator"
    footer_text: str = "SignLearn AI — Sign Language Learning & Assessment Platform"
    is_active: bool = True


@router.get("")
def list_certificates(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all earned certificates for current learner (or all for Admin / Trainers)."""
    if current_user.role in ["ADMIN", "ACCESSIBILITY_TRAINER"]:
        certs = db.query(Certificate).order_by(Certificate.issued_at.desc()).all()
    elif current_user.role == "INSTRUCTOR":
        # Get courses managed by this instructor
        instructor_course_ids = [
            c.course_id for c in db.query(Course).filter(Course.instructor_id == current_user.user_id).all()
        ]
        certs = db.query(Certificate).filter(
            Certificate.course_id.in_(instructor_course_ids)
        ).order_by(Certificate.issued_at.desc()).all() if instructor_course_ids else []
    else:
        certs = db.query(Certificate).filter(
            Certificate.user_id == current_user.user_id
        ).order_by(Certificate.issued_at.desc()).all()

    return [
        {
            "certificate_id": c.certificate_id,
            "cert_code": c.cert_code,
            "user_id": c.user_id,
            "course_id": c.course_id,
            "full_name": c.full_name,
            "course_name": c.course_name,
            "course_description": c.course_description,
            "score_percentage": c.score_percentage,
            "completion_percentage": c.completion_percentage or 100.0,
            "cert_level": c.cert_level,
            "cert_type": c.cert_type or "COURSE_COMPLETION",
            "trainer_name": c.trainer_name,
            "admin_name": c.admin_name,
            "issued_at": c.issued_at.isoformat() if c.issued_at else None
        } for c in certs
    ]


@router.get("/templates", dependencies=[Depends(require_any_role(["ADMIN", "INSTRUCTOR", "ACCESSIBILITY_TRAINER"]))])
def list_certificate_templates(
    db: Session = Depends(get_db)
):
    """List all configured certificate templates."""
    templates = db.query(CertificateTemplate).all()
    result = []
    for t in templates:
        course = db.query(Course).filter(Course.course_id == t.course_id).first() if t.course_id else None
        result.append({
            "template_id": t.template_id,
            "course_id": t.course_id,
            "course_title": course.title if course else "Global Default Template",
            "title": t.title,
            "subtitle": t.subtitle,
            "statement_text": t.statement_text,
            "cert_level": t.cert_level,
            "layout_style": t.layout_style,
            "trainer_name": t.trainer_name,
            "trainer_title": t.trainer_title,
            "admin_name": t.admin_name,
            "admin_title": t.admin_title,
            "footer_text": t.footer_text,
            "is_active": t.is_active,
            "created_at": t.created_at.isoformat() if t.created_at else None
        })
    return result


@router.get("/templates/course/{course_id}")
def get_course_certificate_template(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get the certificate template assigned to a specific course (or default)."""
    course = db.query(Course).filter(Course.course_id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    template = db.query(CertificateTemplate).filter(
        CertificateTemplate.course_id == course_id
    ).first()

    if not template:
        # Fallback to global template
        template = db.query(CertificateTemplate).filter(
            CertificateTemplate.course_id == None
        ).first()

    # Dynamic signatory resolution for preview
    trainer_name, trainer_title, admin_name, admin_title = cert_service.resolve_signatories(db, course, template)

    if template:
        return {
            "template_id": template.template_id,
            "course_id": course_id,
            "course_title": course.title,
            "title": template.title,
            "subtitle": template.subtitle,
            "statement_text": template.statement_text,
            "cert_level": template.cert_level or course.difficulty,
            "layout_style": template.layout_style,
            "trainer_name": template.trainer_name or trainer_name,
            "trainer_title": template.trainer_title or trainer_title,
            "admin_name": template.admin_name or admin_name,
            "admin_title": template.admin_title or admin_title,
            "footer_text": template.footer_text,
            "is_active": template.is_active
        }

    return {
        "template_id": None,
        "course_id": course_id,
        "course_title": course.title,
        "title": "Certificate of Completion",
        "subtitle": "Sign Language Learning & Assessment Platform",
        "statement_text": "This certificate is proudly presented to",
        "cert_level": course.difficulty,
        "layout_style": "CLASSIC_ACADEMIC",
        "trainer_name": trainer_name,
        "trainer_title": trainer_title,
        "admin_name": admin_name,
        "admin_title": admin_title,
        "footer_text": "SignLearn AI — Sign Language Learning & Assessment Platform",
        "is_active": True
    }


@router.post("/templates", dependencies=[Depends(require_any_role(["ADMIN", "INSTRUCTOR"]))])
def create_or_update_course_template(
    data: CertificateTemplateSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create or configure a certificate template for a course."""
    if data.course_id:
        course = db.query(Course).filter(Course.course_id == data.course_id).first()
        if not course:
            raise HTTPException(status_code=404, detail="Course not found")

        # Instructor authorization check
        if current_user.role == "INSTRUCTOR" and course.instructor_id != current_user.user_id:
            raise HTTPException(status_code=403, detail="You can only configure certificate templates for your own courses")

        existing = db.query(CertificateTemplate).filter(
            CertificateTemplate.course_id == data.course_id
        ).first()

        if existing:
            existing.title = data.title
            existing.subtitle = data.subtitle
            existing.statement_text = data.statement_text
            existing.cert_level = data.cert_level
            existing.layout_style = data.layout_style
            existing.trainer_name = data.trainer_name
            existing.trainer_title = data.trainer_title
            existing.admin_name = data.admin_name
            existing.admin_title = data.admin_title
            existing.footer_text = data.footer_text
            existing.is_active = data.is_active
            existing.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(existing)
            return {"message": "Certificate template updated successfully", "template_id": existing.template_id}

    new_template = CertificateTemplate(
        course_id=data.course_id,
        title=data.title,
        subtitle=data.subtitle,
        statement_text=data.statement_text,
        cert_level=data.cert_level,
        layout_style=data.layout_style,
        trainer_name=data.trainer_name,
        trainer_title=data.trainer_title,
        admin_name=data.admin_name,
        admin_title=data.admin_title,
        footer_text=data.footer_text,
        is_active=data.is_active
    )
    db.add(new_template)
    db.commit()
    db.refresh(new_template)

    return {"message": "Certificate template created successfully", "template_id": new_template.template_id}


@router.put("/templates/{template_id}", dependencies=[Depends(require_any_role(["ADMIN", "INSTRUCTOR"]))])
def update_certificate_template(
    template_id: int,
    data: CertificateTemplateSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update an existing certificate template."""
    template = db.query(CertificateTemplate).filter(CertificateTemplate.template_id == template_id).first()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    if template.course_id and current_user.role == "INSTRUCTOR":
        course = db.query(Course).filter(Course.course_id == template.course_id).first()
        if course and course.instructor_id != current_user.user_id:
            raise HTTPException(status_code=403, detail="You can only edit templates for your own courses")

    template.title = data.title
    template.subtitle = data.subtitle
    template.statement_text = data.statement_text
    template.cert_level = data.cert_level
    template.layout_style = data.layout_style
    template.trainer_name = data.trainer_name
    template.trainer_title = data.trainer_title
    template.admin_name = data.admin_name
    template.admin_title = data.admin_title
    template.footer_text = data.footer_text
    template.is_active = data.is_active
    template.updated_at = datetime.utcnow()
    db.commit()

    return {"message": "Certificate template updated successfully", "template_id": template.template_id}


@router.post("/generate/course/{course_id}")
def generate_course_certificate_for_learner(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    On-demand certificate issuance endpoint.
    Strictly verifies course lesson completion AND passing final assessment score.
    Returns existing certificate if already issued (idempotent).
    """
    course = db.query(Course).filter(Course.course_id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    # 1. Check existing certificate
    existing = db.query(Certificate).filter(
        Certificate.user_id == current_user.user_id,
        Certificate.course_id == course_id
    ).first()
    if existing:
        return {
            "message": "Certificate already issued",
            "certificate_id": existing.certificate_id,
            "cert_code": existing.cert_code,
            "score_percentage": existing.score_percentage,
            "cert_level": existing.cert_level,
            "issued_at": existing.issued_at.isoformat() if existing.issued_at else None
        }

    # 2. Check total lessons vs completed lessons
    modules = db.query(CourseModule).filter(CourseModule.course_id == course_id).all()
    module_ids = [m.module_id for m in modules]
    all_lessons = db.query(CourseLesson).filter(CourseLesson.module_id.in_(module_ids)).all() if module_ids else []
    lesson_ids = [l.lesson_id for l in all_lessons]

    completed_count = 0
    if lesson_ids:
        completed_count = db.query(LessonCompletion).filter(
            LessonCompletion.user_id == current_user.user_id,
            LessonCompletion.course_lesson_id.in_(lesson_ids)
        ).count()

    total_lessons = len(lesson_ids)
    if total_lessons > 0 and completed_count < total_lessons:
        raise HTTPException(
            status_code=400,
            detail=f"Course incomplete: {completed_count}/{total_lessons} lessons completed. Complete all lessons before certificate generation."
        )

    # 3. Check passing final assessment attempt
    assessment = db.query(CourseAssessment).filter(CourseAssessment.course_id == course_id).first()
    if not assessment:
        raise HTTPException(status_code=400, detail="No assessment configured for this course")

    best_passed_attempt = db.query(AssessmentAttempt).filter(
        AssessmentAttempt.assessment_id == assessment.assessment_id,
        AssessmentAttempt.user_id == current_user.user_id,
        AssessmentAttempt.passed == True,
        AssessmentAttempt.status == "COMPLETED"
    ).order_by(AssessmentAttempt.score_percentage.desc()).first()

    if not best_passed_attempt:
        raise HTTPException(
            status_code=400,
            detail=f"Certificate locked: You must pass the final assessment with a score >= {assessment.passing_score}%."
        )

    # Issue Certificate
    cert = cert_service.issue_certificate(db, current_user, course, best_passed_attempt)
    return {
        "message": "Certificate issued successfully",
        "certificate_id": cert.certificate_id,
        "cert_code": cert.cert_code,
        "score_percentage": cert.score_percentage,
        "cert_level": cert.cert_level,
        "issued_at": cert.issued_at.isoformat() if cert.issued_at else None
    }


@router.get("/{cert_code}")
def get_certificate_detail(
    cert_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get single certificate detail by cert_code."""
    cert = db.query(Certificate).filter(Certificate.cert_code == cert_code).first()
    if not cert:
        raise HTTPException(status_code=404, detail="Certificate not found")

    # Authorization: Learner can only view their own certificate; Admin/Instructors/Trainers can view all
    if current_user.role == "LEARNER" and cert.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Unauthorized access to certificate")

    return {
        "certificate_id": cert.certificate_id,
        "cert_code": cert.cert_code,
        "full_name": cert.full_name,
        "course_name": cert.course_name,
        "course_description": cert.course_description,
        "score_percentage": cert.score_percentage,
        "completion_percentage": cert.completion_percentage or 100.0,
        "cert_level": cert.cert_level,
        "cert_type": cert.cert_type or "COURSE_COMPLETION",
        "trainer_name": cert.trainer_name,
        "admin_name": cert.admin_name,
        "issued_at": cert.issued_at.isoformat() if cert.issued_at else None
    }


@router.get("/{cert_code}/pdf")
def download_certificate_pdf(
    cert_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Download landscape academic certificate PDF."""
    cert = db.query(Certificate).filter(Certificate.cert_code == cert_code).first()
    if not cert:
        raise HTTPException(status_code=404, detail="Certificate not found")

    # Authorization: Learner can only download their own certificate; Admin/Trainers can download all; Instructors can download for their courses
    if current_user.role == "LEARNER" and cert.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="You are not authorized to download this certificate")
    elif current_user.role == "INSTRUCTOR":
        if cert.user_id != current_user.user_id:
            course = db.query(Course).filter(Course.course_id == cert.course_id).first() if cert.course_id else None
            if not course or course.instructor_id != current_user.user_id:
                raise HTTPException(status_code=403, detail="You are not authorized to download this certificate")

    # Fetch template if associated or course default
    template = None
    if cert.template_id:
        template = db.query(CertificateTemplate).filter(CertificateTemplate.template_id == cert.template_id).first()
    if not template and cert.course_id:
        template = db.query(CertificateTemplate).filter(CertificateTemplate.course_id == cert.course_id).first()

    pdf_bytes = cert_service.generate_pdf(cert, template=template, db=db)

    filename = f"SignLearn_Certificate_{cert.cert_code}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        }
    )
