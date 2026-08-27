"""
Pydantic schemas for the prediction API.

Two ways to get a prediction, both routed through the same
`PredictionEngine.predict()`:

1. The frontend already ran MediaPipe in-browser (current LiveCameraTab
   behaviour) and posts the 21 landmarks directly.
2. The frontend (or another client) posts a raw base64 JPEG/PNG frame and
   asks the backend to run MediaPipe + the model server-side.
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, conlist, model_validator


class Landmark(BaseModel):
    """A single MediaPipe hand landmark in normalized image coordinates."""

    x: float = Field(..., description="Normalized X coordinate (0-1)")
    y: float = Field(..., description="Normalized Y coordinate (0-1)")
    z: float = Field(..., description="Relative depth, smaller values are closer to camera")


class PredictionRequest(BaseModel):
    """
    Request payload for a single-hand gesture prediction.

    Provide EITHER `landmarks` (21 MediaPipe points, already extracted
    client-side) OR `image_base64` (a raw frame; the server will run
    MediaPipe itself). Providing both is fine -- `landmarks` takes priority.
    """

    landmarks: Optional[conlist(Landmark, min_length=21, max_length=21)] = Field(
        default=None, description="Exactly 21 MediaPipe hand landmarks, if already extracted client-side"
    )
    image_base64: Optional[str] = Field(
        default=None, description="Base64-encoded JPEG/PNG frame, if landmarks were not extracted client-side"
    )
    hand_label: Optional[str] = Field(
        default="Right", description="Handedness reported by MediaPipe (Left/Right)"
    )

    @model_validator(mode="after")
    def _require_input(self) -> "PredictionRequest":
        if self.landmarks is None and not self.image_base64:
            raise ValueError("Provide either `landmarks` (21 points) or `image_base64`.")
        return self

    class Config:
        json_schema_extra = {
            "example": {
                "landmarks": [{"x": 0.5, "y": 0.5, "z": 0.0} for _ in range(21)],
                "hand_label": "Right",
            }
        }


class GesturePrediction(BaseModel):
    """A single candidate label with its confidence score."""

    label: str = Field(..., description="Predicted gesture / letter label, e.g. 'A'")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Model confidence, 0-1")


class PredictionResponse(BaseModel):
    """Full response returned by POST /predict."""

    predictions: List[GesturePrediction] = Field(
        ..., description="Ranked candidate predictions, highest confidence first"
    )
    top_label: str = Field(..., description="Highest confidence label")
    top_confidence: float = Field(..., ge=0.0, le=1.0)
    hand_detected: bool = Field(..., description="Whether a hand was found in the frame")
    landmarks_valid: bool = Field(..., description="Whether exactly 21 landmarks passed validation")
    processing_time: float = Field(
        ..., description="Time in seconds the engine took to produce this prediction"
    )
    model_name: str = Field(..., description="Name of the model that served this prediction")
    timestamp: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat(),
        description="UTC ISO-8601 timestamp of the prediction",
    )

    class Config:
        protected_namespaces = ()
        json_schema_extra = {
            "example": {
                "predictions": [
                    {"label": "A", "confidence": 0.94},
                    {"label": "E", "confidence": 0.04},
                    {"label": "S", "confidence": 0.02},
                ],
                "top_label": "A",
                "top_confidence": 0.94,
                "hand_detected": True,
                "landmarks_valid": True,
                "processing_time": 0.0123,
                "model_name": "Random Forest (n_estimators=200)",
                "timestamp": "2026-07-23T10:15:30.123456",
            }
        }
