"""
assessment_result.py
-----------------------
Sprint 5 / Phase 16: the structured, versioned result of analyzing
ONE gesture attempt. This is the internal, rich representation the
new assessment engine produces - app/schemas/attempt.py's
AttemptResponse (the existing API contract) is extended with a subset
of these fields for backward compatibility rather than replaced; see
assessment_service.py for how the two are reconciled.
"""

from pydantic import BaseModel, Field


class ComponentScores(BaseModel):
    """Phase 13: explainable sub-scores, all on a consistent 0-100 scale."""
    finger_configuration_score: float = Field(..., ge=0, le=100)
    shape_score: float = Field(..., ge=0, le=100)
    orientation_score: float = Field(..., ge=0, le=100)
    stability_score: float = Field(..., ge=0, le=100)


class DetectedIssue(BaseModel):
    feature: str
    finger: str | None
    category: str
    direction: str
    severity: float = Field(..., ge=0, le=1)
    message: str


class FeedbackBlock(BaseModel):
    primary: str | None
    secondary: list[str] = Field(default_factory=list)


class AssessmentResult(BaseModel):
    expected_gesture: str
    predicted_gesture: str | None
    is_correct: bool

    classification_confidence: float | None = Field(None, description="Raw RandomForest probability for its top class.")
    gesture_quality_score: float = Field(..., ge=0, le=100, description="Geometry-derived - NOT copied from classifier confidence.")
    stability_score: float = Field(..., ge=0, le=100, description="Temporal stability, 0-100 (realtime_pipeline's 0-1 score * 100).")
    overall_assessment_score: float = Field(..., ge=0, le=100)

    state: str

    component_scores: ComponentScores
    detected_issues: list[DetectedIssue] = Field(default_factory=list)
    feedback: FeedbackBlock

    model_version: str | None
    reference_profile_version: str | None
    assessment_engine_version: str
    inference_time_ms: float | None
