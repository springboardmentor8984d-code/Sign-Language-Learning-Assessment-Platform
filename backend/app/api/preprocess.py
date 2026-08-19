from fastapi import APIRouter

from backend.app.services.preprocessing_service import (
    PreprocessingService
)

router = APIRouter(
    prefix="/preprocess",
    tags=["Preprocessing"]
)

service = PreprocessingService()


@router.post("/")
def preprocess_dataset():

    return service.build_dataset()