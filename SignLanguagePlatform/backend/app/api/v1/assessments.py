"""
Assessment endpoints.

Split by prefix:
  /api/v1/assessments/admin/*  -- admin-only (role enforced via
                                   get_current_admin), assessment builder
                                   CRUD + results.
  /api/v1/assessments/*        -- learner-facing: self-assessment
                                   creation, listing published
                                   assessments, taking flow (start/next
                                   question/submit answer/complete).

Ownership is enforced inside the service layer (every attempt/question
lookup is filtered by the authenticated user's id) -- not just by which
frontend route the request came from.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_instructor, get_current_user
from app.database.session import get_db
from app.models.assessment_entities import ASSESSMENT_STATUS_PUBLISHED, Assessment
from app.models.user import ROLE_ADMIN, User
from app.schemas.assessment_flow import (
    AssessmentOut,
    CreatePictureAssessmentRequest,
    CreatePracticeAssessmentRequest,
    SelfAssessmentRequest,
    StartAttemptResponse,
    SubmitPictureAnswerRequest,
    SubmitPracticeAnswerRequest,
    UpdateAssessmentRequest,
)
from app.services.assessment.admin_assessment_service import (
    AdminAssessmentService,
    AssessmentNotFoundError,
    AssessmentPermissionError,
    InvalidAssessmentConfigError,
)
from app.services.assessment.learner_assessment_service import (
    AssessmentAccessError,
    AssessmentStateError,
    LearnerAssessmentService,
)

router = APIRouter(prefix="/api/v1/assessments", tags=["Assessments"])
admin_service = AdminAssessmentService()
learner_service = LearnerAssessmentService()


# ======================================================================
# ADMIN / INSTRUCTOR -- Assessment Builder (both roles share this
# builder; ownership is enforced per-assessment inside the service --
# an Instructor may only manage assessments they personally created,
# while an Admin may manage any of them).
# ======================================================================
@router.post("/admin/practice", response_model=AssessmentOut, tags=["Admin"])
async def create_practice_assessment(
    payload: CreatePracticeAssessmentRequest,
    current_user: User = Depends(get_current_instructor),
    db: Session = Depends(get_db),
) -> AssessmentOut:
    try:
        assessment = admin_service.create_practice_assessment(
            db,
            created_by=current_user.id,
            title=payload.title,
            description=payload.description or "",
            gestures=payload.gestures,
            passing_score=payload.passing_score,
            time_limit_seconds=payload.time_limit_seconds,
            randomize_questions=payload.randomize_questions,
        )
    except InvalidAssessmentConfigError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return AssessmentOut.from_model(assessment)


@router.post("/admin/picture", response_model=AssessmentOut, tags=["Admin"])
async def create_picture_assessment(
    payload: CreatePictureAssessmentRequest,
    current_user: User = Depends(get_current_instructor),
    db: Session = Depends(get_db),
) -> AssessmentOut:
    try:
        assessment = admin_service.create_picture_assessment(
            db,
            created_by=current_user.id,
            title=payload.title,
            description=payload.description or "",
            questions=[q.model_dump() for q in payload.questions],
            passing_score=payload.passing_score,
            time_limit_seconds=payload.time_limit_seconds,
            randomize_questions=payload.randomize_questions,
            randomize_options=payload.randomize_options,
        )
    except InvalidAssessmentConfigError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return AssessmentOut.from_model(assessment)


@router.get("/admin", response_model=list[AssessmentOut], tags=["Admin"])
async def list_admin_assessments(
    current_user: User = Depends(get_current_instructor), db: Session = Depends(get_db)
) -> list[AssessmentOut]:
    # Admins see every assessment; Instructors see only the ones they authored.
    scope = None if current_user.role == ROLE_ADMIN else current_user.id
    assessments = admin_service.list_assessments(db, created_by=scope)
    return [AssessmentOut.from_model(a) for a in assessments]


@router.get("/admin/{assessment_id}", response_model=AssessmentOut, tags=["Admin"])
async def get_admin_assessment(
    assessment_id: str, current_user: User = Depends(get_current_instructor), db: Session = Depends(get_db)
) -> AssessmentOut:
    try:
        assessment = admin_service.get(db, assessment_id)
    except AssessmentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return AssessmentOut.from_model(assessment)


@router.patch("/admin/{assessment_id}", response_model=AssessmentOut, tags=["Admin"])
async def update_admin_assessment(
    assessment_id: str,
    payload: UpdateAssessmentRequest,
    current_user: User = Depends(get_current_instructor),
    db: Session = Depends(get_db),
) -> AssessmentOut:
    try:
        assessment = admin_service.update_assessment(
            db, assessment_id, actor=current_user, **payload.model_dump(exclude_unset=True)
        )
    except AssessmentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AssessmentPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return AssessmentOut.from_model(assessment)


@router.post("/admin/{assessment_id}/publish", response_model=AssessmentOut, tags=["Admin"])
async def publish_assessment(
    assessment_id: str, current_user: User = Depends(get_current_instructor), db: Session = Depends(get_db)
) -> AssessmentOut:
    try:
        assessment = admin_service.publish(db, assessment_id, actor=current_user)
    except AssessmentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AssessmentPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except InvalidAssessmentConfigError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return AssessmentOut.from_model(assessment)


@router.post("/admin/{assessment_id}/unpublish", response_model=AssessmentOut, tags=["Admin"])
async def unpublish_assessment(
    assessment_id: str, current_user: User = Depends(get_current_instructor), db: Session = Depends(get_db)
) -> AssessmentOut:
    try:
        assessment = admin_service.unpublish(db, assessment_id, actor=current_user)
    except AssessmentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AssessmentPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return AssessmentOut.from_model(assessment)


@router.delete("/admin/{assessment_id}", tags=["Admin"])
async def delete_assessment(
    assessment_id: str, current_user: User = Depends(get_current_instructor), db: Session = Depends(get_db)
) -> dict:
    try:
        admin_service.delete(db, assessment_id, actor=current_user)
    except AssessmentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AssessmentPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return {"deleted": True, "assessment_id": assessment_id}


@router.get("/admin/{assessment_id}/results", tags=["Admin"])
async def get_assessment_results(
    assessment_id: str, current_user: User = Depends(get_current_instructor), db: Session = Depends(get_db)
) -> dict:
    try:
        attempts = admin_service.get_results(db, assessment_id, actor=current_user)
    except AssessmentNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except AssessmentPermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return {
        "assessment_id": assessment_id,
        "total_attempts": len(attempts),
        "results": [
            {
                "attempt_id": a.id,
                "user_id": a.user_id,
                "learner_name": a.user.full_name,
                "score": a.score,
                "passed": a.passed,
                "completed_at": a.completed_at.isoformat() if a.completed_at else None,
            }
            for a in attempts
        ],
    }


# ======================================================================
# LEARNER -- discovering + taking assessments
# ======================================================================
@router.get("", response_model=list[AssessmentOut])
async def list_published_assessments(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[AssessmentOut]:
    assessments = (
        db.query(Assessment)
        .filter(Assessment.status == ASSESSMENT_STATUS_PUBLISHED, Assessment.is_self_assessment.is_(False))
        .order_by(Assessment.created_at.desc())
        .all()
    )
    return [AssessmentOut.from_model(a) for a in assessments]


@router.post("/self-assessment", response_model=AssessmentOut)
async def create_self_assessment(
    payload: SelfAssessmentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssessmentOut:
    assessment = learner_service.create_self_assessment(
        db,
        question_count=payload.question_count,
        passing_score=payload.passing_score,
        assessment_type=payload.assessment_type,
    )
    return AssessmentOut.from_model(assessment)


@router.post("/{assessment_id}/start", response_model=StartAttemptResponse)
async def start_assessment(
    assessment_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> StartAttemptResponse:
    try:
        attempt = learner_service.start_attempt(db, current_user.id, assessment_id)
    except AssessmentAccessError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return StartAttemptResponse(
        attempt_id=attempt.id,
        assessment_id=attempt.assessment_id,
        assessment_title=attempt.assessment.title,
        assessment_type=attempt.assessment.type,
        total_questions=attempt.total_questions,
        passing_score=attempt.passing_score_snapshot,
    )


@router.get("/attempts/{attempt_id}/next-question")
async def get_next_question(
    attempt_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> dict:
    try:
        question = learner_service.get_next_question(db, current_user.id, attempt_id)
    except AssessmentAccessError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if question is None:
        return {"done": True}
    return {"done": False, **question}


@router.post("/attempts/{attempt_id}/answer/picture")
async def answer_picture_question(
    attempt_id: str,
    payload: SubmitPictureAnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    try:
        return learner_service.submit_picture_answer(
            db, current_user.id, attempt_id, payload.question_id, payload.selected_option
        )
    except (AssessmentAccessError, AssessmentStateError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/attempts/{attempt_id}/answer/practice")
async def answer_practice_question(
    attempt_id: str,
    payload: SubmitPracticeAnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    landmark_sequence = None
    if payload.landmark_sequence:
        landmark_sequence = [
            [coord for lm in frame for coord in (lm.x, lm.y, lm.z)] for frame in payload.landmark_sequence
        ]
    try:
        return learner_service.submit_practice_answer(
            db,
            current_user.id,
            attempt_id,
            payload.question_id,
            payload.predicted_label,
            stable_confidence=payload.stable_confidence,
            response_time_seconds=payload.response_time_seconds,
            landmark_sequence=landmark_sequence,
            feedback=payload.feedback,
        )
    except (AssessmentAccessError, AssessmentStateError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/attempts/{attempt_id}/complete")
async def complete_assessment(
    attempt_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> dict:
    try:
        return learner_service.complete_attempt(db, current_user.id, attempt_id)
    except AssessmentAccessError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/attempts/{attempt_id}/result")
async def get_attempt_result(
    attempt_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> dict:
    try:
        return learner_service.get_attempt_result(db, current_user.id, attempt_id)
    except AssessmentAccessError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/attempts/history")
async def list_my_attempts(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[dict]:
    attempts = learner_service.list_user_attempts(db, current_user.id)
    return [
        {
            "attempt_id": a.id,
            "assessment_title": a.assessment.title,
            "score": a.score,
            "passed": a.passed,
            "completed_at": a.completed_at.isoformat() if a.completed_at else None,
        }
        for a in attempts
    ]
