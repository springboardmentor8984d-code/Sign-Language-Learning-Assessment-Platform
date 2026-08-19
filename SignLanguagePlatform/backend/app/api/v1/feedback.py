from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.v1.deps import get_current_user
from app.models.user import User
from app.schemas.feedback import FeedbackRequest, FeedbackResponse
from app.services.feedback.feedback_engine import FeedbackEngine

router = APIRouter(prefix="/api/v1/feedback", tags=["Feedback"])
feedback_engine = FeedbackEngine()


@router.post("", response_model=FeedbackResponse)
async def get_feedback(
    payload: FeedbackRequest, current_user: User = Depends(get_current_user)
) -> FeedbackResponse:
    landmarks = (
        [(lm.x, lm.y, lm.z) for lm in payload.landmarks] if payload.landmarks else None
    )
    messages = feedback_engine.evaluate(
        expected_label=payload.expected_label,
        predicted_label=payload.predicted_label,
        confidence=payload.confidence,
        landmarks=landmarks,
    )
    is_correct = payload.expected_label.strip().upper() == payload.predicted_label.strip().upper()
    return FeedbackResponse(is_correct=is_correct, messages=messages)
