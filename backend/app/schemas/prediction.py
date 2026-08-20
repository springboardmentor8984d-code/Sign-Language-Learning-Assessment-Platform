from pydantic import BaseModel
from typing import Optional, List, Dict


class PredictionResponse(BaseModel):

    predicted_letter: str
    confidence: float
    processing_time: float
    landmarks: Optional[List[Dict[str, float]]] = None