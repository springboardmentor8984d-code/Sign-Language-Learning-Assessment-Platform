from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.predict import Landmark


class FeedbackRequest(BaseModel):
    expected_label: str
    predicted_label: str
    confidence: float
    landmarks: Optional[List[Landmark]] = Field(default=None, min_length=21, max_length=21)


class FeedbackResponse(BaseModel):
    is_correct: bool
    messages: List[str]
