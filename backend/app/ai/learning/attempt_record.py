from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any


@dataclass
class AttemptRecord:

    student: str
    expected_gesture: str
    predicted_gesture: str
    correct: bool
    confidence: float
    inference_time_ms: float
    model_version: str
    timestamp: str = None
    session_id: Optional[int] = None
    gesture_stability: float = 1.0
    overall_score: float = 100.0
    feedback: Optional[Dict[str, Any]] = None
    next_recommended_alphabet: Optional[str] = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()

    def to_dict(self):
        d = {
            "student": self.student,
            "expected_gesture": self.expected_gesture,
            "predicted_gesture": self.predicted_gesture,
            "correct": self.correct,
            "confidence": self.confidence,
            "inference_time_ms": self.inference_time_ms,
            "model_version": self.model_version,
            "timestamp": self.timestamp,
            "gesture_stability": self.gesture_stability,
            "overall_score": self.overall_score
        }

        if self.session_id is not None:
            d["session_id"] = self.session_id
        if self.feedback is not None:
            d["feedback"] = self.feedback
        if self.next_recommended_alphabet is not None:
            d["next_recommended_alphabet"] = self.next_recommended_alphabet

        return d