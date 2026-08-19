from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.predict import Landmark


class StartSessionRequest(BaseModel):
    unit: str = Field(default="alphabet", description="Lesson unit, e.g. 'alphabet', 'numbers'")


class SessionOut(BaseModel):
    id: str
    unit: str
    started_at: datetime
    ended_at: Optional[datetime] = None
    total_attempts: int
    correct_attempts: int

    class Config:
        from_attributes = True


class AssessmentAttemptRequest(BaseModel):
    """One practice/assessment attempt: the learner was shown `expected_label`
    and their handshape (landmarks or frame) is scored against it."""

    expected_label: str = Field(..., description="The letter/gesture the learner was asked to sign")
    session_id: Optional[str] = Field(default=None, description="Practice session this attempt belongs to")
    landmarks: Optional[List[Landmark]] = Field(default=None, min_length=21, max_length=21)
    image_base64: Optional[str] = Field(default=None)
    hand_label: Optional[str] = Field(default="Right")


class AssessmentAttemptResponse(BaseModel):
    attempt_id: str
    expected_label: str
    predicted_label: str
    confidence: float
    is_correct: bool
    inference_time: float
    gesture_accuracy: float = Field(..., description="0-1 score for this single attempt")
    session_accuracy: float = Field(..., description="Running accuracy for the current session")
    session_attempt_count: int
    feedback: List[str] = Field(default_factory=list, description="Rule-based corrective feedback messages")
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
