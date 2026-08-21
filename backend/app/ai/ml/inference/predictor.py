"""
predictor.py
--------------
The production AI engine's single public interface:

    predict(image) -> PredictionResult

Internally this runs the full pipeline:

    Raw Image -> MediaPipe Hand Detection -> 21 Landmarks ->
    Feature Validation -> Feature Normalization -> 63-D Feature Vector ->
    Model Loading -> Prediction -> Probability Calculation ->
    Confidence Threshold -> PredictionResult

Callers (e.g. gesture_service.py) only need to call predict() - they
never touch MediaPipe, the model file, or normalization directly.
That's what makes this "a self-contained AI module another developer
can integrate without modifying internal ML code."
"""

import logging
import time

import cv2
import mediapipe as mp
import numpy as np

from app.ai.ml.inference.model_loader import load_latest_model
from app.ai.ml.inference.prediction_result import PredictionResult
from app.ai.ml.preprocessing.normalization import NUM_LANDMARKS, normalize_row
from app.ai.utils.frame_ops import downscale_for_ai
from app.core.config import settings

logger = logging.getLogger(__name__)

# A single, reused detector instance (static_image_mode=True: each
# predict() call is treated as an independent image, not a video
# stream frame-to-frame).
_detector = mp.solutions.hands.Hands(
    static_image_mode=True,
    max_num_hands=1,
    min_detection_confidence=0.5,
)


def _extract_raw_landmarks(image: np.ndarray) -> list[float] | None:
    """Returns 63 raw (x,y,z) values, or None if no hand was detected."""
    image = downscale_for_ai(image)
    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    results = _detector.process(rgb_image)

    if not results.multi_hand_landmarks:
        return None

    hand_landmarks = results.multi_hand_landmarks[0]

    # Feature validation: MediaPipe should always give exactly 21
    # landmarks for a detected hand, but we check defensively rather
    # than trust that blindly.
    if len(hand_landmarks.landmark) != NUM_LANDMARKS:
        return None

    flat_values = []
    for lm in hand_landmarks.landmark:
        flat_values.extend([lm.x, lm.y, lm.z])
    return flat_values


def predict(image: np.ndarray) -> PredictionResult:
    start = time.perf_counter()

    raw_landmarks = _extract_raw_landmarks(image)
    if raw_landmarks is None:
        elapsed_ms = round((time.perf_counter() - start) * 1000, 3)
        return PredictionResult(
            status="no_hand", gesture=None, confidence=None,
            model_version=None, inference_time_ms=elapsed_ms,
        )

    features = normalize_row(raw_landmarks)

    model, model_version = load_latest_model()
    if model is None:
        elapsed_ms = round((time.perf_counter() - start) * 1000, 3)
        return PredictionResult(
            status="model_unavailable", gesture=None, confidence=None,
            model_version=None, inference_time_ms=elapsed_ms, landmarks=features,
        )

    if hasattr(model, "predict_proba"):
        probabilities = model.predict_proba([features])[0]
        best_index = int(np.argmax(probabilities))
        gesture = model.classes_[best_index]
        confidence = round(float(probabilities[best_index]), 4)
    else:
        gesture = model.predict([features])[0]
        confidence = None

    elapsed_ms = round((time.perf_counter() - start) * 1000, 3)

    status = "ok"
    if confidence is not None and confidence < settings.CONFIDENCE_THRESHOLD:
        status = "low_confidence"

    result = PredictionResult(
        status=status, gesture=str(gesture), confidence=confidence,
        model_version=model_version, inference_time_ms=elapsed_ms, landmarks=features,
    )

    # Inference metadata at DEBUG - this runs on every submitted attempt,
    # so it must not flood normal INFO-level logs.
    logger.debug(
        "status=%s gesture=%s confidence=%s model_version=%s inference_time_ms=%s",
        result.status, result.gesture, result.confidence, result.model_version, result.inference_time_ms,
    )

    return result


def predict_from_bytes(image_bytes: bytes) -> PredictionResult:
    """Convenience wrapper for callers that have raw uploaded image bytes (e.g. a FastAPI UploadFile)."""
    np_array = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(np_array, cv2.IMREAD_COLOR)
    if image is None:
        return PredictionResult(
            status="no_hand", gesture=None, confidence=None,
            model_version=None, inference_time_ms=0.0,
        )
    return predict(image)
