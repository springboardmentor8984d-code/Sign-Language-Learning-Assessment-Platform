from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_user
from app.api.v1.predict import prediction_engine
from app.database.session import get_db
from app.models.user import User
from app.schemas.assessment import (
    AssessmentAttemptRequest,
    AssessmentAttemptResponse,
    SessionOut,
    StartSessionRequest,
)
from app.services.assessment.assessment_service import AssessmentEngine

router = APIRouter(prefix="/api/v1/assessment", tags=["Assessment"])
assessment_engine = AssessmentEngine(prediction_engine=prediction_engine)


@router.post("/session/start", response_model=SessionOut)
async def start_session(
    payload: StartSessionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SessionOut:
    session = assessment_engine.start_session(db, current_user.id, payload.unit)
    return SessionOut.model_validate(session)


@router.post("/session/{session_id}/end", response_model=SessionOut)
async def end_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SessionOut:
    session = assessment_engine.end_session(db, session_id, current_user.id)
    if session is None:
        raise HTTPException(status_code=404, detail="Practice session not found.")
    return SessionOut.model_validate(session)


@router.post("/attempt", response_model=AssessmentAttemptResponse)
async def submit_attempt(
    payload: AssessmentAttemptRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AssessmentAttemptResponse:
    landmarks = (
        [(lm.x, lm.y, lm.z) for lm in payload.landmarks] if payload.landmarks else None
    )

    try:
        result = assessment_engine.score_attempt(
            db=db,
            user_id=current_user.id,
            expected_label=payload.expected_label,
            landmarks=landmarks,
            image_base64=payload.image_base64,
            hand_label=payload.hand_label or "Right",
            session_id=payload.session_id,
        )
    except Exception as exc:  # pragma: no cover - defensive guard
        raise HTTPException(status_code=500, detail=f"Assessment failed: {exc}") from exc

    return AssessmentAttemptResponse(**result)
