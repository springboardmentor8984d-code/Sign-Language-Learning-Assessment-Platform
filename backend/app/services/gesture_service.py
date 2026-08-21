"""
gesture_service.py
-------------------
Business logic for gesture prediction. Tries the real AI engine
(app.ai.ml.inference.predictor) first.

Behavior by AI result status:
  - "ok" / "low_confidence" -> return the real prediction (landmarks
                                 included, for the Feedback Engine)
  - "no_hand"                -> raise NoHandDetectedError (the router
                                 turns this into a clear 422 response -
                                 we do NOT silently return a fake
                                 gesture for a photo with no hand in it)
  - "model_unavailable"      -> fall back to the dummy stub, purely as
                                 a dev convenience for before a model
                                 has been trained. Once a real model
                                 exists (models/checkpoints/model_v*.joblib),
                                 this branch never triggers.

IMPORTANT: this file must never import cv2 or mediapipe directly.
Those libraries are only allowed inside app/ai/ - predictor.py is
where that happens; this service only calls its predict_from_bytes()
interface.
"""

import random
import time

from app.ai.ml.inference.predictor import predict_from_bytes
from app.schemas.prediction import PredictionResponse
from app.services.exceptions import NoHandDetectedError


class GestureService:
    _DUMMY_GESTURES = ["A", "B", "C", "Hello", "Thanks", "Yes", "No"]

    def predict(self, image_bytes: bytes | None = None) -> PredictionResponse:
        if image_bytes:
            ai_result = predict_from_bytes(image_bytes)

            if ai_result.status in ("ok", "low_confidence"):
                return PredictionResponse(
                    gesture=ai_result.gesture,
                    confidence=ai_result.confidence,
                    processing_time=round(ai_result.inference_time_ms / 1000, 6),
                    landmarks=ai_result.landmarks,
                    model_version=ai_result.model_version,
                )

            if ai_result.status == "no_hand":
                raise NoHandDetectedError(
                    "No hand detected in the uploaded image. "
                    "Make sure a hand is clearly visible and try again."
                )

            # status == "model_unavailable" -> dev-only fallback below.

        return self._dummy_predict()

    def _dummy_predict(self) -> PredictionResponse:
        start_time = time.perf_counter()
        gesture = random.choice(self._DUMMY_GESTURES)
        confidence = round(random.uniform(0.70, 0.99), 4)
        elapsed = time.perf_counter() - start_time
        return PredictionResponse(
            gesture=gesture,
            confidence=confidence,
            processing_time=round(elapsed, 6),
        )
