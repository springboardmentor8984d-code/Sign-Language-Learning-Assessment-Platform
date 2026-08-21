from pydantic import BaseModel, Field


class PredictionResponse(BaseModel):
    gesture: str = Field(..., description="Predicted ASL gesture/class label")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Model confidence score (0-1)")
    processing_time: float = Field(..., description="Model inference time in seconds")
    landmarks: list[float] | None = Field(
        default=None,
        description="Internal: normalized 63-value landmark vector, used by the Feedback Engine. "
                    "Not required reading for API consumers of /predict."
    )
    model_version: str | None = Field(
        default=None,
        description="Which model_v*.joblib produced this prediction (Sprint 5 Phase 18: reproducibility).",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "gesture": "A",
                "confidence": 0.9423,
                "processing_time": 0.0187,
            }
        }
