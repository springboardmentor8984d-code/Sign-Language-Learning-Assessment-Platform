from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class AttemptSubmissionRequest(BaseModel):
    student: str = "Learner"
    expected_gesture: str
    predicted_gesture: str
    confidence: float = 0.0
    inference_time_ms: float = 0.0
    model_version: str = "v1.0"
    request_id: Optional[str] = None
    session_id: Optional[int] = None
    gesture_stability: Optional[float] = 1.0
    unstable_frames: Optional[int] = 0
    validation_status: Optional[str] = "VALID"


class AttemptSubmissionResponse(BaseModel):
    status: str = "ASSESSED"
    student: str
    expected_gesture: str
    predicted_gesture: str
    correct: bool
    confidence: float
    inference_time_ms: float
    model_version: str
    timestamp: str
    session_id: Optional[int] = None
    gesture_stability: Optional[float] = 1.0
    overall_score: Optional[float] = 100.0
    feedback: Optional[Dict[str, Any]] = None
    next_recommended_alphabet: Optional[str] = None
    recommendations: Optional[List[Dict[str, Any]]] = None
