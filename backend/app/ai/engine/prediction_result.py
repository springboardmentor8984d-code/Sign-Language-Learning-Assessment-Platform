from dataclasses import dataclass
from typing import Optional, List, Dict, Any


@dataclass
class PredictionResult:

    gesture: str

    confidence: float

    model_version: str

    inference_time_ms: float

    landmarks: Optional[List[Dict[str, float]]] = None