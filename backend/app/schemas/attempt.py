from datetime import datetime

from pydantic import BaseModel


class AttemptRecord(BaseModel):
    session_id: str
    lesson_id: int
    expected_sign: str
    predicted_sign: str
    correct: bool
    confidence: float | None
    inference_time_ms: float | None
    time_taken_seconds: float | None
    unstable_frames: int
    gesture_stability_score: float
    overall_assessment_score: float
    feedback: list[str]
    timestamp: datetime


class AttemptResponse(BaseModel):
    expected_sign: str
    predicted_sign: str
    correct: bool
    confidence: float | None
    overall_gesture_accuracy: float
    session_accuracy: float
    session_attempts: int
    time_taken_seconds: float | None
    unstable_frames: int
    gesture_stability_score: float
    overall_assessment_score: float
    feedback: list[str]
    next_lesson_id: int | None

    # --- Sprint 5: Sign Accuracy Assessment + Explainable Feedback ---
    # Additive fields only - every field above is unchanged, so any
    # existing frontend code reading this response keeps working
    # without modification. `confidence` above already IS
    # classification_confidence; it's also exposed under this clearer
    # name so new frontend code never has to guess which concept it is
    # (see docs/sign_accuracy_assessment.md §1).
    classification_confidence: float | None = None
    gesture_quality_score: float | None = None
    assessment_state: str | None = None
    primary_feedback: str | None = None
    secondary_feedback: list[str] = []
    component_scores: dict | None = None
    detected_issues: list[dict] = []
    model_version: str | None = None
    reference_profile_version: str | None = None
    assessment_engine_version: str | None = None
    debug: dict | None = None  # Phase 29: only populated when ASSESSMENT_DEBUG=true - never for normal learner UI
