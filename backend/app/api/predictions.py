from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool

from app.schemas.prediction import PredictionResponse
from app.services.exceptions import NoHandDetectedError
from app.services.gesture_service import GestureService

router = APIRouter()
gesture_service = GestureService()


@router.post("/predict", response_model=PredictionResponse)
async def predict(file: UploadFile = File(...)) -> PredictionResponse:
    image_bytes = await file.read()
    try:
        return await run_in_threadpool(gesture_service.predict, image_bytes)
    except NoHandDetectedError as e:
        raise HTTPException(status_code=422, detail=str(e))
