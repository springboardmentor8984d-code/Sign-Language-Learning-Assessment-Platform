"""
Real-time gesture pipeline endpoints.

These are ADDITIVE to the existing API surface:
  - POST /api/v1/predict            (unchanged, single-frame prediction)
  - POST /api/v1/assessment/attempt (unchanged, manual "Check" flow)

New endpoints here support the continuous real-time flow while reusing
the exact same PredictionEngine / AssessmentEngine / FeedbackEngine
instances as the rest of the app (no second model, no duplicated
business logic):

  - GET  /api/v1/realtime/config          shared tuning constants
  - POST /api/v1/realtime/validate-frame  cheap per-frame validation facts
  - POST /api/v1/realtime/attempt         persist + score one accepted
                                           stable-gesture event
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.v1.assessment import assessment_engine
from app.api.v1.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.realtime import (
    FeedbackItemOut,
    FrameValidationRequest,
    FrameValidationResponse,
    RealtimeConfigResponse,
    StableAttemptRequest,
    StableAttemptResponse,
)
from app.services.realtime import config as realtime_config
from app.services.realtime.frame_validator import FrameValidationInput, FrameValidator

logger = logging.getLogger("asl_pipeline.api.realtime")

router = APIRouter(prefix="/api/v1/realtime", tags=["Real-Time Pipeline"])
frame_validator = FrameValidator()


@router.get("/config", response_model=RealtimeConfigResponse)
async def get_realtime_config() -> RealtimeConfigResponse:
    return RealtimeConfigResponse(
        temporal_buffer_size=realtime_config.TEMPORAL_BUFFER_SIZE,
        stable_frame_threshold=realtime_config.STABLE_FRAME_THRESHOLD,
        cooldown_release_frames=realtime_config.COOLDOWN_RELEASE_FRAMES,
        min_stable_frame_confidence=realtime_config.MIN_STABLE_FRAME_CONFIDENCE,
    )


@router.post("/validate-frame", response_model=FrameValidationResponse)
async def validate_frame(payload: FrameValidationRequest) -> FrameValidationResponse:
    hand_landmarks = (
        [(lm.x, lm.y, lm.z) for lm in payload.hand_landmarks] if payload.hand_landmarks else None
    )
    frame_input = FrameValidationInput(
        hand_landmarks=hand_landmarks,
        num_hands_detected=payload.num_hands_detected,
        num_people_detected=payload.num_people_detected,
        pose_visibility_scores=payload.pose_visibility_scores,
    )
    result = frame_validator.validate(frame_input)
    return FrameValidationResponse(**result.to_dict())


@router.post("/attempt", response_model=StableAttemptResponse)
async def submit_stable_attempt(
    payload: StableAttemptRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StableAttemptResponse:
    landmark_sequence = None
    if payload.landmark_sequence:
        landmark_sequence = [
            [coord for lm in frame for coord in (lm.x, lm.y, lm.z)] for frame in payload.landmark_sequence
        ]

    validation_facts = {
        "person_detected": payload.person_detected,
        "hand_detected": payload.hand_detected,
        "hand_complete": payload.hand_complete,
        "body_visible": payload.body_visible,
        "multiple_people": payload.multiple_people,
        "hand_centered": payload.hand_centered,
    }

    try:
        result = assessment_engine.score_stable_attempt(
            db=db,
            user_id=current_user.id,
            expected_label=payload.expected_label,
            predicted_label=payload.predicted_label,
            stable_confidence=payload.stable_confidence,
            inference_time=payload.inference_time,
            completion_time_seconds=payload.completion_time_seconds,
            unstable_frame_count=payload.unstable_frame_count,
            invalid_frame_count=payload.invalid_frame_count,
            landmark_sequence=landmark_sequence,
            expected_label_probability=payload.expected_label_probability,
            session_id=payload.session_id,
            validation_facts=validation_facts,
        )
    except Exception as exc:  # pragma: no cover - defensive guard
        logger.exception("Stable attempt scoring failed")
        raise HTTPException(status_code=500, detail=f"Stable attempt scoring failed: {exc}") from exc

    return StableAttemptResponse(
        attempt_id=result["attempt_id"],
        expected_label=result["expected_label"],
        predicted_label=result["predicted_label"],
        is_correct=result["is_correct"],
        stable_confidence=result["stable_confidence"],
        inference_time=result["inference_time"],
        completion_time_seconds=result["completion_time_seconds"],
        unstable_frame_count=result["unstable_frame_count"],
        invalid_frame_count=result["invalid_frame_count"],
        gesture_stability_score=result["gesture_stability_score"],
        hand_shape_score=result["hand_shape_score"],
        overall_assessment_score=result["overall_assessment_score"],
        session_accuracy=result["session_accuracy"],
        session_attempt_count=result["session_attempt_count"],
        feedback=[FeedbackItemOut(**f) for f in result["feedback"]],
    )
