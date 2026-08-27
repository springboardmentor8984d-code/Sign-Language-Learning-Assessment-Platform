from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.predict import Landmark


class RealtimeConfigResponse(BaseModel):
    """Constants the frontend should use so both sides of the real-time
    pipeline agree without hardcoding a second copy of these numbers."""

    temporal_buffer_size: int
    stable_frame_threshold: int
    cooldown_release_frames: int
    min_stable_frame_confidence: float


class FeedbackItemOut(BaseModel):
    code: str
    severity: str
    message: str


class StableAttemptRequest(BaseModel):
    """
    One accepted stable-gesture event, as produced client-side by the
    browser's real-time pipeline (continuous MediaPipe Hands/Pose ->
    frame validation -> temporal buffer -> stable gesture detector, all
    mirrored client-side for zero-lag UX) and now being persisted +
    scored server-side.

    `predicted_label`/`stable_confidence` come from repeated calls into
    the SAME existing `/api/v1/predict` endpoint during stabilization --
    this endpoint does not run a second/different model.
    """

    expected_label: str
    predicted_label: str
    stable_confidence: float = Field(..., ge=0.0, le=1.0)
    inference_time: float = Field(..., ge=0.0, description="Most recent single-frame inference latency (seconds)")
    completion_time_seconds: Optional[float] = Field(
        default=None, description="Time from first COLLECTING frame to ACCEPTED, in seconds"
    )
    unstable_frame_count: int = Field(default=0, ge=0)
    invalid_frame_count: int = Field(default=0, ge=0)
    session_id: Optional[str] = None
    expected_label_probability: Optional[float] = Field(
        default=None, ge=0.0, le=1.0, description="Model's probability mass on the expected label, if not top-1"
    )

    landmark_sequence: Optional[List[List[Landmark]]] = Field(
        default=None,
        description="Buffered sequence of 21-landmark hand frames captured while stabilizing (for stability scoring)",
    )

    person_detected: bool = True
    hand_detected: bool = True
    hand_complete: bool = True
    body_visible: bool = True
    multiple_people: bool = False
    hand_centered: bool = True


class StableAttemptResponse(BaseModel):
    attempt_id: str
    expected_label: str
    predicted_label: str
    is_correct: bool
    stable_confidence: float
    inference_time: float
    completion_time_seconds: Optional[float] = None
    unstable_frame_count: int
    invalid_frame_count: int
    gesture_stability_score: float
    hand_shape_score: float
    overall_assessment_score: float
    session_accuracy: float
    session_attempt_count: int
    feedback: List[FeedbackItemOut] = Field(default_factory=list)
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class FrameValidationRequest(BaseModel):
    """Lightweight per-frame validation check -- used by the frontend to
    get real-time feedback (e.g. 'no hand detected') without running a
    full prediction on every single frame."""

    hand_landmarks: Optional[List[Landmark]] = Field(default=None, min_length=21, max_length=21)
    num_hands_detected: int = 0
    num_people_detected: int = 0
    pose_visibility_scores: Optional[List[float]] = None


class FrameValidationResponse(BaseModel):
    valid: bool
    person_detected: bool
    hand_detected: bool
    hand_complete: bool
    body_visible: bool
    multiple_people: bool
    hand_centered: bool
    reason: Optional[str] = None
