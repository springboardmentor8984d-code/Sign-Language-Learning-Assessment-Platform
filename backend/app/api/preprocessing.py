"""
preprocessing.py
------------------
Task 5: POST /preprocess endpoint. Router only handles the HTTP layer;
PreprocessingService owns the actual orchestration.
"""

from fastapi import APIRouter, HTTPException, Query

from app.schemas.preprocessing import PreprocessingResponse
from app.services.preprocessing_service import PreprocessingService

router = APIRouter()


@router.post("/preprocess", response_model=PreprocessingResponse)
def preprocess(limit: int | None = Query(None, description="Optional: limit images per class, for a quick test run")):
    try:
        service = PreprocessingService()
        summary = service.run(limit=limit)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return PreprocessingResponse(
        success=True,
        message="Dataset preprocessing completed.",
        data=summary,
    )
