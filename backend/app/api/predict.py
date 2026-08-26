from fastapi import APIRouter

from app.schemas.prediction import PredictionResponse
from app.services.gesture_service import GestureService

router = APIRouter()

# One shared instance for now - in Week 3, this is where a trained
# model would be loaded once and reused across requests.
gesture_service = GestureService()


@router.post("/predict", response_model=PredictionResponse)
def predict():
    """
    Returns a gesture prediction. Currently returns dummy data from
    GestureService - the router itself contains no prediction logic,
    it only delegates.
    """
    return gesture_service.predict()
from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional
from services.gesture_service import GestureService

router = APIRouter()
gesture_service = GestureService()

class PredictRequest(BaseModel):
    landmarks: Optional[List[float]] = None

@router.post("/predict")
def predict(request: PredictRequest = None):
    landmarks = request.landmarks if request else None
    result = gesture_service.predict(landmarks)
    return result
