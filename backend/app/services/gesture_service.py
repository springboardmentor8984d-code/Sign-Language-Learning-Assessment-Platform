"""
gesture_service.py

This service sits between the API router and the actual AI logic.
The router should never contain prediction logic itself - it just
calls this service and returns whatever it gets back.

Right now predict() returns dummy values, since we don't have a
trained classifier yet (that's Week 3). Importantly, the ROUTER
doesn't know or care that this is dummy data - when the real model
is ready, only the inside of this class changes. The API contract
(the schema, the endpoint) stays exactly the same.
"""

import time
import logging
from typing import Optional
from app.schemas.prediction import PredictionResponse

logger = logging.getLogger(__name__)


class GestureService:
    def __init__(self):
        self._engine = None
        try:
            from app.ai.ml.inference.engine import get_engine
            self._engine = get_engine()
        except Exception as e:
            logger.warning(f"Could not load gesture recognition engine: {e}. Falling back to mock predictions.")

    def predict(self, image_bytes: Optional[bytes] = None) -> PredictionResponse:
        """
        Returns a prediction. If image_bytes and the model engine are available,
        uses the real ML pipeline. Otherwise, returns a dummy prediction.
        """
        start_time = time.time()

        if image_bytes is not None and self._engine is not None:
            try:
                from app.ai.ml.inference.engine import predict_from_bytes
                res = predict_from_bytes(image_bytes)
                # Map PredictionResult to PredictionResponse
                return PredictionResponse(
                    success=res.success,
                    predicted_class=res.predicted_class,
                    confidence=res.confidence,
                    processing_time=res.total_time_ms / 1000.0,
                    landmarks=res.landmarks,
                    probabilities=res.probabilities,
                    model_version=res.model_version,
                    error=res.error,
                    has_person=res.has_person,
                    hand_count=res.hand_count,
                    upper_body_visible=res.upper_body_visible,
                    partial_hand_visible=res.partial_hand_visible,
                    hand_centered=res.hand_centered,
                )
            except Exception as e:
                logger.error(f"Inference error: {e}")

        # Fallback dummy predictions
        processing_time = time.time() - start_time
        return PredictionResponse(
            success=True,
            predicted_class="A",
            confidence=0.9,
            processing_time=processing_time,
            landmarks=[0.5] * 63,
            probabilities={"A": 0.9, "B": 0.1},
            model_version="mock-v1",
            has_person=True,
            hand_count=1,
            upper_body_visible=True,
            partial_hand_visible=False,
            hand_centered=True,
        )
import time
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai.ml.inference.gesture_engine import GestureEngine

class GestureService:
    def __init__(self):
        self.engine = GestureEngine()

    def predict(self, landmarks: list = None):
        start_time = time.time()

        if landmarks is None:
            # Stub response when no landmarks provided
            return {
                "prediction": "A",
                "confidence": 0.95,
                "processing_time": round(time.time() - start_time, 4),
                "hands_detected": 0,
                "landmarks": None,
                "model_version": "gesture_classifier"
            }

        result = self.engine.predict(landmarks)

        return {
            "prediction": result.prediction,
            "confidence": result.confidence,
            "processing_time": round(result.inference_time_ms / 1000, 4),
            "hands_detected": 1 if result.landmarks_detected else 0,
            "landmarks": None,
            "model_version": result.model_version
        }
