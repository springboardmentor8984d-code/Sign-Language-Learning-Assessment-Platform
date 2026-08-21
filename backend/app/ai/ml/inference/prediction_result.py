"""
prediction_result.py
-----------------------
The structured output of the AI engine's predict() call. Every stage
of the pipeline (detection, normalization, model, confidence
thresholding) ultimately produces one of these - it's the only thing
callers outside the AI module need to know about.
"""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class PredictionResult:
    status: str  # "ok" | "no_hand" | "low_confidence" | "model_unavailable"
    gesture: str | None
    confidence: float | None
    model_version: str | None
    inference_time_ms: float
    landmarks: list[float] | None = None  # normalized 63-value vector, when a hand was detected
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "gesture": self.gesture,
            "confidence": self.confidence,
            "model_version": self.model_version,
            "inference_time_ms": self.inference_time_ms,
            "timestamp": self.timestamp,
        }
