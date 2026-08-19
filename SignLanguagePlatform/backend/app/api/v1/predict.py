"""
Gesture prediction router.

Exposes:
    POST /api/v1/predict         -> PredictionResponse (real Random Forest engine)
    GET  /api/v1/predict/labels  -> list of supported labels
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException

from app.schemas.predict import GesturePrediction, PredictionRequest, PredictionResponse
from app.services.prediction.engine import PredictionEngine, PredictionEngineError

logger = logging.getLogger("asl_pipeline.api.predict")

router = APIRouter(prefix="/api/v1/predict", tags=["Gesture Prediction"])

# Single shared instance -- loads the model/scaler/label-encoder once at
# import time and reuses them for every request.
try:
    prediction_engine = PredictionEngine()
except PredictionEngineError as exc:  # pragma: no cover - fails fast at startup
    logger.error("Failed to initialize PredictionEngine: %s", exc)
    raise


@router.post(
    "",
    response_model=PredictionResponse,
    summary="Predict a gesture / letter from 21 hand landmarks or a raw frame",
)
async def predict_gesture(payload: PredictionRequest) -> PredictionResponse:
    landmarks = (
        [(lm.x, lm.y, lm.z) for lm in payload.landmarks] if payload.landmarks else None
    )

    try:
        result = prediction_engine.predict(
            landmarks=landmarks,
            image_base64=payload.image_base64,
            hand_label=payload.hand_label or "Right",
        )
    except PredictionEngineError as exc:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {exc}") from exc
    except Exception as exc:  # pragma: no cover - defensive guard
        logger.exception("Unexpected prediction failure")
        raise HTTPException(status_code=500, detail=f"Prediction failed: {exc}") from exc

    return PredictionResponse(
        predictions=[
            GesturePrediction(label=c.label, confidence=c.confidence) for c in result.predictions
        ],
        top_label=result.top_label,
        top_confidence=result.top_confidence,
        hand_detected=result.hand_detected,
        landmarks_valid=result.landmarks_valid,
        processing_time=result.processing_time,
        model_name=result.model_name,
    )


@router.get("/labels", summary="List all gesture labels the model can predict", response_model=list)
async def list_labels() -> list:
    return prediction_engine.class_names
