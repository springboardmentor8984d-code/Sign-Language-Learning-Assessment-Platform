from typing import Optional
from pydantic import BaseModel


class PredictionResponse(BaseModel):
    """
    Response returned by the /predict endpoint.
    """
    success: bool
    predicted_class: Optional[str] = None
    confidence: Optional[float] = None
    processing_time: float
    landmarks: Optional[list[float]] = None
    probabilities: Optional[dict[str, float]] = None
    model_version: Optional[str] = None
    error: Optional[str] = None
    has_person: bool = False
    hand_count: int = 0
    upper_body_visible: bool = False
    partial_hand_visible: bool = False
    hand_centered: bool = False
from pydantic import BaseModel

class PredictionResponse(BaseModel):
    prediction: str
    confidence: float
    processing_time: float
