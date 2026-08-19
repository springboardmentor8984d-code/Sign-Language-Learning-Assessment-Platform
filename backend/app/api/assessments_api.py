from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List

from backend.app.database.session import get_db
from backend.app.core.dependencies import get_current_user
from backend.app.models.user import User
from backend.app.models.course import Course
from backend.app.models.course_assessment import CourseAssessment
from backend.app.models.assessment_question import AssessmentQuestion
from backend.app.models.assessment_attempt import AssessmentAttempt
from backend.app.models.assessment_answer import AssessmentAnswer
from backend.app.models.course_enrollment import CourseEnrollment
from backend.app.models.notification import Notification
from backend.app.models.certificate import Certificate
from backend.app.services.certificate_service import CertificateService

router = APIRouter(
    prefix="/assessments",
    tags=["Assessments"]
)

cert_service = CertificateService()


class AnswerSubmitSchema(BaseModel):
    question_id: int
    expected_sign: str
    predicted_sign: str
    confidence: float
    inference_time_ms: float = 0.0


@router.get("")
def list_assessments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List all ACTIVE assessments available to current learner for enrolled courses."""
    enrollments = db.query(CourseEnrollment).filter(
        CourseEnrollment.user_id == current_user.user_id
    ).all()

    enrolled_course_ids = [e.course_id for e in enrollments]

    if current_user.role in ["ADMIN", "INSTRUCTOR"]:
        # Admin/instructor see all active assessments
        assessments = db.query(CourseAssessment).filter(
            CourseAssessment.is_active == True
        ).all()
    else:
        assessments = db.query(CourseAssessment).filter(
            CourseAssessment.course_id.in_(enrolled_course_ids),
            CourseAssessment.is_active == True
        ).all() if enrolled_course_ids else []

    result = []
    for a in assessments:
        c = db.query(Course).filter(Course.course_id == a.course_id).first()
        attempts = db.query(AssessmentAttempt).filter(
            AssessmentAttempt.assessment_id == a.assessment_id,
            AssessmentAttempt.user_id == current_user.user_id
        ).order_by(AssessmentAttempt.started_at.desc()).all()

        best_score = max([att.score_percentage for att in attempts], default=0.0)
        has_passed = any([att.passed for att in attempts])

        result.append({
            "assessment_id": a.assessment_id,
            "course_id": a.course_id,
            "course_title": c.title if c else "Unknown Course",
            "title": a.title,
            "total_questions": a.total_questions,
            "passing_score": a.passing_score,
            "max_attempts": a.max_attempts,
            "attempts_used": len(attempts),
            "best_score": best_score,
            "has_passed": has_passed,
            "time_limit_minutes": a.time_limit_minutes
        })

    return result


@router.get("/{assessment_id}")
def get_assessment(
    assessment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get assessment detail with questions."""
    assessment = db.query(CourseAssessment).filter(
        CourseAssessment.assessment_id == assessment_id,
        CourseAssessment.is_active == True
    ).first()
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")

    course = db.query(Course).filter(Course.course_id == assessment.course_id).first()

    questions = db.query(AssessmentQuestion).filter(
        AssessmentQuestion.assessment_id == assessment_id
    ).order_by(AssessmentQuestion.order_index).all()

    attempts = db.query(AssessmentAttempt).filter(
        AssessmentAttempt.assessment_id == assessment_id,
        AssessmentAttempt.user_id == current_user.user_id
    ).order_by(AssessmentAttempt.started_at.desc()).all()

    return {
        "assessment_id": assessment.assessment_id,
        "course_id": assessment.course_id,
        "course_title": course.title if course else "",
        "title": assessment.title,
        "total_questions": len(questions),
        "passing_score": assessment.passing_score,
        "max_attempts": assessment.max_attempts,
        "attempts_used": len(attempts),
        "time_limit_minutes": assessment.time_limit_minutes,
        "questions": [
            {
                "question_id": q.question_id,
                "sign_letter": q.sign_letter,
                "order_index": q.order_index
            } for q in questions
        ],
        "history": [
            {
                "attempt_id": att.attempt_id,
                "started_at": att.started_at.isoformat() if att.started_at else None,
                "completed_at": att.completed_at.isoformat() if att.completed_at else None,
                "score_percentage": att.score_percentage,
                "passed": att.passed,
                "status": att.status
            } for att in attempts
        ]
    }


@router.get("/{assessment_id}/active-attempt")
def get_active_assessment_attempt(
    assessment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve an existing IN_PROGRESS attempt so refreshes/re-mounts don't create new attempts."""
    assessment = db.query(CourseAssessment).filter(
        CourseAssessment.assessment_id == assessment_id,
        CourseAssessment.is_active == True
    ).first()
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")

    attempt = db.query(AssessmentAttempt).filter(
        AssessmentAttempt.assessment_id == assessment_id,
        AssessmentAttempt.user_id == current_user.user_id,
        AssessmentAttempt.status == "IN_PROGRESS"
    ).order_by(AssessmentAttempt.started_at.desc()).first()

    if not attempt:
        raise HTTPException(status_code=404, detail="No active attempt found")

    questions = db.query(AssessmentQuestion).filter(
        AssessmentQuestion.assessment_id == assessment_id
    ).order_by(AssessmentQuestion.order_index).all()

    return {
        "attempt_id": attempt.attempt_id,
        "assessment_id": assessment_id,
        "total_questions": len(questions),
        "started_at": attempt.started_at.isoformat() if attempt.started_at else None,
        "questions": [
            {
                "question_id": q.question_id,
                "sign_letter": q.sign_letter,
                "order_index": q.order_index
            } for q in questions
        ]
    }


@router.post("/{assessment_id}/start")
def start_assessment_attempt(
    assessment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Start a new formal assessment attempt."""
    assessment = db.query(CourseAssessment).filter(
        CourseAssessment.assessment_id == assessment_id,
        CourseAssessment.is_active == True
    ).first()
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")

    # If there is already an active IN_PROGRESS attempt, return it instead of creating a duplicate
    existing_active = db.query(AssessmentAttempt).filter(
        AssessmentAttempt.assessment_id == assessment_id,
        AssessmentAttempt.user_id == current_user.user_id,
        AssessmentAttempt.status == "IN_PROGRESS"
    ).order_by(AssessmentAttempt.started_at.desc()).first()

    questions = db.query(AssessmentQuestion).filter(
        AssessmentQuestion.assessment_id == assessment_id
    ).order_by(AssessmentQuestion.order_index).all()

    if existing_active:
        return {
            "attempt_id": existing_active.attempt_id,
            "assessment_id": assessment_id,
            "total_questions": len(questions),
            "started_at": existing_active.started_at.isoformat() if existing_active.started_at else None,
            "questions": [
                {
                    "question_id": q.question_id,
                    "sign_letter": q.sign_letter,
                    "order_index": q.order_index
                } for q in questions
            ]
        }

    # Check attempt limit
    user_attempts_count = db.query(AssessmentAttempt).filter(
        AssessmentAttempt.assessment_id == assessment_id,
        AssessmentAttempt.user_id == current_user.user_id
    ).count()

    if assessment.max_attempts > 0 and user_attempts_count >= assessment.max_attempts:
        raise HTTPException(
            status_code=400,
            detail=f"Maximum attempts ({assessment.max_attempts}) reached for this assessment."
        )

    attempt = AssessmentAttempt(
        assessment_id=assessment_id,
        user_id=current_user.user_id,
        course_id=assessment.course_id,
        started_at=datetime.utcnow(),
        total_questions=len(questions),
        correct_answers=0,
        score_percentage=0.0,
        passed=False,
        status="IN_PROGRESS"
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    return {
        "attempt_id": attempt.attempt_id,
        "assessment_id": assessment_id,
        "total_questions": len(questions),
        "started_at": attempt.started_at.isoformat(),
        "questions": [
            {
                "question_id": q.question_id,
                "sign_letter": q.sign_letter,
                "order_index": q.order_index
            } for q in questions
        ]
    }


@router.post("/{assessment_id}/attempt/{attempt_id}/answer")
def submit_assessment_answer(
    assessment_id: int,
    attempt_id: int,
    data: AnswerSubmitSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Submit AI sign recognition result for an assessment question."""
    attempt = db.query(AssessmentAttempt).filter(
        AssessmentAttempt.attempt_id == attempt_id,
        AssessmentAttempt.user_id == current_user.user_id
    ).first()

    if not attempt or attempt.status != "IN_PROGRESS":
        raise HTTPException(status_code=400, detail="Invalid or completed assessment attempt")

    exp = (data.expected_sign or "").strip().upper()
    pred = (data.predicted_sign or "").strip().upper()
    is_correct = (exp == pred) and exp != ""

    answer = AssessmentAnswer(
        attempt_id=attempt_id,
        question_id=data.question_id,
        expected_sign=exp,
        predicted_sign=pred,
        is_correct=is_correct,
        confidence=data.confidence,
        inference_time_ms=data.inference_time_ms
    )
    db.add(answer)
    db.commit()
    db.refresh(answer)

    return {
        "answer_id": answer.answer_id,
        "expected_sign": answer.expected_sign,
        "predicted_sign": answer.predicted_sign,
        "is_correct": is_correct,
        "confidence": answer.confidence
    }


@router.post("/{assessment_id}/attempt/{attempt_id}/complete")
def complete_assessment_attempt(
    assessment_id: int,
    attempt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Finalize attempt, compute score, evaluate pass/fail, generate certificate if passed."""
    attempt = db.query(AssessmentAttempt).filter(
        AssessmentAttempt.attempt_id == attempt_id,
        AssessmentAttempt.user_id == current_user.user_id
    ).first()

    if not attempt:
        raise HTTPException(status_code=404, detail="Attempt not found")

    assessment = db.query(CourseAssessment).filter(CourseAssessment.assessment_id == assessment_id).first()
    course = db.query(Course).filter(Course.course_id == attempt.course_id).first() if assessment else None

    answers = db.query(AssessmentAnswer).filter(AssessmentAnswer.attempt_id == attempt_id).all()
    total_q = len(answers) if answers else (assessment.total_questions if assessment else 1)
    correct_count = sum(1 for a in answers if a.is_correct)

    score_pct = round((correct_count / total_q * 100), 1) if total_q > 0 else 0.0
    passing_score = assessment.passing_score if assessment else 70.0
    is_passed = score_pct >= passing_score

    attempt.completed_at = datetime.utcnow()
    attempt.correct_answers = correct_count
    attempt.score_percentage = score_pct
    attempt.passed = is_passed
    attempt.status = "COMPLETED"
    db.commit()

    certificate = None
    if is_passed and course:
        # Mark course enrollment completed
        enrollment = db.query(CourseEnrollment).filter(
            CourseEnrollment.user_id == current_user.user_id,
            CourseEnrollment.course_id == course.course_id
        ).first()

        if enrollment:
            enrollment.status = "COMPLETED"
            enrollment.completed_at = datetime.utcnow()
            db.commit()

        # Issue Certificate
        cert_model = cert_service.issue_certificate(db, current_user, course, attempt)
        certificate = {
            "certificate_id": cert_model.certificate_id,
            "cert_code": cert_model.cert_code,
            "score_percentage": cert_model.score_percentage,
            "cert_level": cert_model.cert_level,
            "issued_at": cert_model.issued_at.isoformat()
        }

        # Create notification
        notif = Notification(
            user_id=current_user.user_id,
            title="Course Completed & Certificate Issued! 🎉",
            message=f"Congratulations! You passed '{course.title}' with {score_pct}% score and earned a {cert_model.cert_level} Certificate (ID: {cert_model.cert_code}).",
            type="SUCCESS"
        )
        db.add(notif)
        db.commit()
    else:
        notif = Notification(
            user_id=current_user.user_id,
            title="Assessment Result",
            message=f"You scored {score_pct}% on '{assessment.title}'. Passing score is {passing_score}%. Keep practicing and try again!",
            type="WARNING"
        )
        db.add(notif)
        db.commit()

    return {
        "attempt_id": attempt.attempt_id,
        "score_percentage": score_pct,
        "correct_answers": correct_count,
        "total_questions": total_q,
        "passed": is_passed,
        "passing_score": passing_score,
        "certificate": certificate,
        "answers": [
            {
                "question_id": a.question_id,
                "expected_sign": a.expected_sign,
                "predicted_sign": a.predicted_sign,
                "is_correct": a.is_correct,
                "confidence": a.confidence
            } for a in answers
        ]
    }


@router.get("/{assessment_id}/active-attempt")
def get_active_attempt(
    assessment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Return an existing IN_PROGRESS attempt for the current user on this assessment, if one exists.
    Used by the frontend to resume an attempt rather than create a duplicate on page refresh.
    Returns 404 if no in-progress attempt exists (frontend will then call /start).
    """
    assessment = db.query(CourseAssessment).filter(
        CourseAssessment.assessment_id == assessment_id,
        CourseAssessment.is_active == True
    ).first()
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")

    attempt = db.query(AssessmentAttempt).filter(
        AssessmentAttempt.assessment_id == assessment_id,
        AssessmentAttempt.user_id == current_user.user_id,
        AssessmentAttempt.status == "IN_PROGRESS"
    ).order_by(AssessmentAttempt.started_at.desc()).first()

    if not attempt:
        raise HTTPException(status_code=404, detail="No active in-progress attempt")

    questions = db.query(AssessmentQuestion).filter(
        AssessmentQuestion.assessment_id == assessment_id
    ).order_by(AssessmentQuestion.order_index).all()

    return {
        "attempt_id": attempt.attempt_id,
        "assessment_id": assessment_id,
        "total_questions": len(questions),
        "started_at": attempt.started_at.isoformat(),
        "questions": [
            {
                "question_id": q.question_id,
                "sign_letter": q.sign_letter,
                "order_index": q.order_index
            } for q in questions
        ]
    }


@router.get("/{assessment_id}/latest-result")
def get_latest_assessment_result(
    assessment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Retrieve the most recent completed assessment attempt for this user so page refreshes never render blank."""
    assessment = db.query(CourseAssessment).filter(CourseAssessment.assessment_id == assessment_id).first()
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")

    course = db.query(Course).filter(Course.course_id == assessment.course_id).first()

    attempt = db.query(AssessmentAttempt).filter(
        AssessmentAttempt.assessment_id == assessment_id,
        AssessmentAttempt.user_id == current_user.user_id,
        AssessmentAttempt.status == "COMPLETED"
    ).order_by(AssessmentAttempt.completed_at.desc()).first()

    if not attempt:
        raise HTTPException(status_code=404, detail="No completed attempt found for this assessment")

    answers = db.query(AssessmentAnswer).filter(AssessmentAnswer.attempt_id == attempt.attempt_id).all()

    cert_model = db.query(Certificate).filter(
        Certificate.user_id == current_user.user_id,
        Certificate.course_id == assessment.course_id
    ).first()

    cert_data = None
    if cert_model:
        cert_data = {
            "certificate_id": cert_model.certificate_id,
            "cert_code": cert_model.cert_code,
            "score_percentage": cert_model.score_percentage,
            "cert_level": cert_model.cert_level,
            "issued_at": cert_model.issued_at.isoformat() if cert_model.issued_at else None
        }

    return {
        "attempt_id": attempt.attempt_id,
        "course_title": course.title if course else "Course Assessment",
        "score_percentage": attempt.score_percentage,
        "correct_answers": attempt.correct_answers,
        "total_questions": len(answers) or assessment.total_questions,
        "passed": attempt.passed,
        "passing_score": assessment.passing_score,
        "certificate": cert_data,
        "answers": [
            {
                "question_id": a.question_id,
                "expected_sign": a.expected_sign,
                "predicted_sign": a.predicted_sign,
                "is_correct": a.is_correct,
                "confidence": a.confidence
            } for a in answers
        ]
    }
