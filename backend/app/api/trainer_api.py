from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.app.database.session import get_db
from backend.app.core.dependencies import get_current_user
from backend.app.core.roles import require_any_role
from backend.app.models.user import User
from backend.app.models.practice_session import PracticeSession
from backend.app.models.practice_attempt import PracticeAttempt
from backend.app.models.course_enrollment import CourseEnrollment
from backend.app.models.assessment_attempt import AssessmentAttempt
from backend.app.models.certificate import Certificate
from backend.app.services.report_service import ReportService

router = APIRouter(
    prefix="/trainer",
    tags=["Accessibility Trainer"]
)

report_service = ReportService()


@router.get("/dashboard", dependencies=[Depends(require_any_role(["ACCESSIBILITY_TRAINER", "ADMIN"]))])
def trainer_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Accessibility Trainer summary overview."""
    total_learners = db.query(User).filter(User.role == "LEARNER").count()
    total_practice_sessions = db.query(PracticeSession).count()
    total_practice_attempts = db.query(PracticeAttempt).count()
    total_certificates = db.query(Certificate).count()

    # Identify most challenging alphabets platform-wide
    incorrect_counts = db.query(
        PracticeAttempt.expected_sign,
        func.count(PracticeAttempt.attempt_id)
    ).filter(
        PracticeAttempt.is_correct == False,
        PracticeAttempt.expected_sign != None
    ).group_by(PracticeAttempt.expected_sign).order_by(
        func.count(PracticeAttempt.attempt_id).desc()
    ).limit(5).all()

    weak_signs = [ic[0] for ic in incorrect_counts]

    return {
        "trainer_name": current_user.full_name,
        "total_learners": total_learners,
        "total_practice_sessions": total_practice_sessions,
        "total_practice_attempts": total_practice_attempts,
        "total_certificates_earned": total_certificates,
        "platform_weak_signs": weak_signs
    }


@router.get("/learners", dependencies=[Depends(require_any_role(["ACCESSIBILITY_TRAINER", "ADMIN"]))])
def get_trainer_learners(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """View all learners with practice stats, accuracy, weak signs, and certification readiness."""
    learners = db.query(User).filter(User.role == "LEARNER").all()

    result = []
    for learner in learners:
        report = report_service.generate_performance_report(db, learner)

        certs = db.query(Certificate).filter(Certificate.user_id == learner.user_id).all()
        enrollments = db.query(CourseEnrollment).filter(CourseEnrollment.user_id == learner.user_id).all()

        result.append({
            "user_id": learner.user_id,
            "full_name": learner.full_name,
            "email": learner.email,
            "total_attempts": report.get("total_attempts", 0),
            "accuracy": report.get("accuracy", 0.0),
            "average_confidence": round(report.get("average_confidence", 0.0) * 100, 1),
            "weak_alphabets": report.get("weak_alphabets", []),
            "courses_enrolled": len(enrollments),
            "certificates_count": len(certs),
            "certifications": [
                {
                    "cert_code": c.cert_code,
                    "course_name": c.course_name,
                    "cert_level": c.cert_level,
                    "score": c.score_percentage
                } for c in certs
            ]
        })

    return result


@router.get("/learners/{learner_id}/detail", dependencies=[Depends(require_any_role(["ACCESSIBILITY_TRAINER", "ADMIN"]))])
def get_learner_detail_for_trainer(
    learner_id: int,
    db: Session = Depends(get_db)
):
    """Detailed accessibility report for a specific learner to tailor support."""
    learner = db.query(User).filter(User.user_id == learner_id).first()
    if not learner:
        raise HTTPException(status_code=404, detail="Learner not found")

    report = report_service.generate_performance_report(db, learner)

    assessment_attempts = db.query(AssessmentAttempt).filter(
        AssessmentAttempt.user_id == learner_id
    ).order_by(AssessmentAttempt.started_at.desc()).all()

    certs = db.query(Certificate).filter(Certificate.user_id == learner_id).all()

    return {
        "learner": {
            "user_id": learner.user_id,
            "full_name": learner.full_name,
            "email": learner.email
        },
        "performance_report": report,
        "assessment_attempts": [
            {
                "attempt_id": a.attempt_id,
                "course_id": a.course_id,
                "started_at": a.started_at.isoformat() if a.started_at else None,
                "score_percentage": a.score_percentage,
                "passed": a.passed,
                "status": a.status
            } for a in assessment_attempts
        ],
        "certificates": [
            {
                "cert_code": c.cert_code,
                "course_name": c.course_name,
                "cert_level": c.cert_level,
                "issued_at": c.issued_at.isoformat() if c.issued_at else None
            } for c in certs
        ]
    }


@router.get("/assessments", dependencies=[Depends(require_any_role(["ACCESSIBILITY_TRAINER", "ADMIN"]))])
def get_trainer_assessments(
    db: Session = Depends(get_db)
):
    """View course assessments and certification metrics for Accessibility Trainers."""
    from backend.app.models.course import Course
    from backend.app.models.course_assessment import CourseAssessment

    assessments = db.query(CourseAssessment).filter(CourseAssessment.is_active == True).all()
    result = []
    for a in assessments:
        c = db.query(Course).filter(Course.course_id == a.course_id).first()
        attempts = db.query(AssessmentAttempt).filter(
            AssessmentAttempt.assessment_id == a.assessment_id
        ).all()
        passed_count = sum(1 for att in attempts if att.passed)

        result.append({
            "assessment_id": a.assessment_id,
            "course_id": a.course_id,
            "course_title": c.title if c else "Unknown Course",
            "title": a.title,
            "total_questions": a.total_questions,
            "passing_score": a.passing_score,
            "max_attempts": a.max_attempts,
            "total_attempts": len(attempts),
            "passed_learners_count": passed_count
        })

    return result
