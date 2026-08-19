"""
PredictionEngine -- the single reusable AI inference component for the
whole platform (used by the prediction API, the assessment engine, and
indirectly the feedback engine).

Pipeline (matches the required architecture exactly):

    Image/Webcam Frame
        |
    MediaPipe
        |
    21 Hand Landmarks
        |
    Landmark Validation
        |
    Feature Engineering
        |
    Scaler
        |
    Random Forest
        |
    Prediction
        |
    Confidence

Design notes for future extensibility (WLASL / LSTM / Transformer):
  - Everything upstream of `_score_features()` (MediaPipe extraction,
    landmark validation) is reusable as-is for a future word-level model
    that consumes a *sequence* of these same per-frame feature vectors.
  - `_score_features()` is the only method that would need to change to
    swap in an LSTM/Transformer classifier (e.g. accept a sequence instead
    of a single feature vector). The public `predict()` contract
    (PredictionResult) does not need to change, so the API and frontend
    stay untouched.
"""

from __future__ import annotations

import logging
import pickle
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import json
import numpy as np

from app.core.config import settings
from app.services.prediction.feature_engineering import (
    LandmarkValidationError,
    compute_engineered_features,
    features_to_ordered_dataframe,
)
from app.services.prediction.landmark_extractor import HandNotDetectedError, LandmarkExtractor

logger = logging.getLogger("asl_pipeline.engine")


@dataclass
class PredictionCandidate:
    label: str
    confidence: float


@dataclass
class PredictionResult:
    predictions: List[PredictionCandidate]
    top_label: str
    top_confidence: float
    hand_detected: bool
    landmarks_valid: bool
    processing_time: float
    model_name: str
    raw_landmarks: Optional[List[Tuple[float, float, float]]] = field(default=None)
    handedness: Optional[str] = field(default=None)


class PredictionEngineError(Exception):
    """Raised for unrecoverable prediction-engine failures (missing artifacts, etc.)."""


class PredictionEngine:
    """
    Loads the trained Random Forest classifier and its companion
    preprocessing artifacts once, then serves `predict()` calls cheaply.

    A single shared instance is created at API startup (see
    app/api/v1/predict.py) and reused across requests.
    """

    def __init__(self) -> None:
        artifacts_dir = settings.AI_ARTIFACTS_DIR
        logger.info("Loading AI artifacts from %s", artifacts_dir)

        self.model = self._load_pickle(artifacts_dir / settings.MODEL_FILE)
        self.scaler = self._load_pickle(artifacts_dir / settings.SCALER_FILE)
        self.label_encoder = self._load_pickle(artifacts_dir / settings.LABEL_ENCODER_FILE)
        self.feature_columns: List[str] = self._load_pickle(
            artifacts_dir / settings.FEATURE_COLUMNS_FILE
        )
        self.metadata: Dict[str, Any] = self._load_metadata(artifacts_dir / settings.MODEL_METADATA_FILE)

        self._validate_artifact_consistency()

        self._landmark_extractor: Optional[LandmarkExtractor] = None

        logger.info(
            "PredictionEngine ready | model=%s | features=%d | classes=%d",
            self.metadata.get("model_name", type(self.model).__name__),
            len(self.feature_columns),
            len(getattr(self.model, "classes_", [])),
        )

    # ------------------------------------------------------------------ #
    # Artifact loading
    # ------------------------------------------------------------------ #
    @staticmethod
    def _load_pickle(path) -> Any:
        try:
            with open(path, "rb") as f:
                return pickle.load(f)
        except FileNotFoundError as exc:
            raise PredictionEngineError(f"Missing required AI artifact: {path}") from exc
        except Exception as exc:  # pragma: no cover - defensive
            raise PredictionEngineError(f"Failed to load artifact {path}: {exc}") from exc

    @staticmethod
    def _load_metadata(path) -> Dict[str, Any]:
        try:
            with open(path, "r") as f:
                return json.load(f)
        except FileNotFoundError:
            logger.warning("model_metadata.json not found at %s; skipping version checks.", path)
            return {}

    def _validate_artifact_consistency(self) -> None:
        expected_count = self.metadata.get("feature_count")
        if expected_count is not None and expected_count != len(self.feature_columns):
            raise PredictionEngineError(
                f"feature_columns.pkl has {len(self.feature_columns)} features but "
                f"model_metadata.json declares {expected_count}. Artifacts are out of sync."
            )

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    @property
    def class_names(self) -> List[str]:
        return list(self.label_encoder.classes_)

    @property
    def model_name(self) -> str:
        return self.metadata.get("model_name", type(self.model).__name__)

    def predict(
        self,
        landmarks: Optional[Sequence[Sequence[float]]] = None,
        image_base64: Optional[str] = None,
        hand_label: str = "Right",
    ) -> PredictionResult:
        """
        Run the full pipeline end-to-end. Accepts EITHER pre-extracted
        `landmarks` (21 x,y,z points) OR a raw `image_base64` frame, in
        which case MediaPipe extraction happens here.
        """
        start_time = time.time()
        raw_landmarks: Optional[List[Tuple[float, float, float]]] = None
        handedness = hand_label
        hand_detected = landmarks is not None

        if landmarks is not None:
            raw_landmarks = [(p[0], p[1], p[2]) for p in landmarks]
        elif image_base64:
            try:
                extractor = self._get_landmark_extractor()
                raw_landmarks, handedness = extractor.extract_from_base64(image_base64)
                hand_detected = True
            except HandNotDetectedError:
                processing_time = time.time() - start_time
                return PredictionResult(
                    predictions=[],
                    top_label="nothing",
                    top_confidence=0.0,
                    hand_detected=False,
                    landmarks_valid=False,
                    processing_time=processing_time,
                    model_name=self.model_name,
                    handedness=None,
                )
        else:
            raise PredictionEngineError("predict() requires either `landmarks` or `image_base64`.")

        try:
            features = compute_engineered_features(raw_landmarks)
            feature_df = features_to_ordered_dataframe(features, self.feature_columns)
            landmarks_valid = True
        except LandmarkValidationError as exc:
            logger.warning("Landmark validation failed: %s", exc)
            processing_time = time.time() - start_time
            return PredictionResult(
                predictions=[],
                top_label="nothing",
                top_confidence=0.0,
                hand_detected=hand_detected,
                landmarks_valid=False,
                processing_time=processing_time,
                model_name=self.model_name,
                raw_landmarks=raw_landmarks,
                handedness=handedness,
            )

        import pandas as pd

        scaled_array = self.scaler.transform(feature_df)
        scaled_df = pd.DataFrame(scaled_array, columns=self.feature_columns)
        candidates = self._score(scaled_df)

        processing_time = time.time() - start_time
        top = candidates[0]

        return PredictionResult(
            predictions=candidates,
            top_label=top.label,
            top_confidence=top.confidence,
            hand_detected=hand_detected,
            landmarks_valid=landmarks_valid,
            processing_time=processing_time,
            model_name=self.model_name,
            raw_landmarks=raw_landmarks,
            handedness=handedness,
        )

    # ------------------------------------------------------------------ #
    # Internal helpers
    # ------------------------------------------------------------------ #
    def _get_landmark_extractor(self) -> LandmarkExtractor:
        # Created lazily since it opens a MediaPipe graph -- only needed
        # for the server-side frame path, not the landmarks-only path.
        if self._landmark_extractor is None:
            self._landmark_extractor = LandmarkExtractor()
        return self._landmark_extractor

    def _score(self, scaled_features: np.ndarray) -> List[PredictionCandidate]:
        """
        Score a single (1, n_features) scaled feature row with the loaded
        classifier. Isolated in its own method so a future sequence model
        (LSTM/Transformer for WLASL) only needs to override this one spot.
        """
        if not hasattr(self.model, "predict_proba"):
            pred = self.model.predict(scaled_features)[0]
            label = self._normalize_label(pred)
            return [PredictionCandidate(label=label, confidence=1.0)]

        proba = self.model.predict_proba(scaled_features)[0]
        model_classes = getattr(self.model, "classes_", self.label_encoder.classes_)

        ranked = sorted(zip(model_classes, proba), key=lambda t: -t[1])
        candidates = [
            PredictionCandidate(label=self._normalize_label(cls), confidence=float(conf))
            for cls, conf in ranked
        ]
        return candidates

    def _normalize_label(self, raw_label: Any) -> str:
        """Model classes_ may be raw strings already, or label-encoded ints,
        depending on how the model was fit. Normalize to a human label."""
        if isinstance(raw_label, (int, np.integer)):
            return str(self.label_encoder.inverse_transform([raw_label])[0])
        return str(raw_label)
