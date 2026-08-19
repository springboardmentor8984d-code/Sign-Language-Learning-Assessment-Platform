import time
import numpy as np

from backend.app.ai.hand_tracking.hand_detector import HandDetector
from backend.app.ai.engine.feature_preprocessor import FeaturePreprocessor
from backend.app.ai.engine.prediction_service import PredictionService
from backend.app.ai.engine.inference_logger import InferenceLogger
from backend.app.ai.engine.prediction_result import PredictionResult
from backend.app.ai.sequence.sequence_buffer import SequenceBuffer


class AIEngine:

    def __init__(self):

        self.hand_detector = HandDetector()
        self.preprocessor = FeaturePreprocessor()
        self.prediction_service = PredictionService()
        self.logger = InferenceLogger()
        self.sequence_buffer = SequenceBuffer(sequence_length=25)

    # --------------------------------------------------
    # Calculate Stability Metric (0.0 to 1.0)
    # --------------------------------------------------

    def calculate_gesture_stability(self) -> float:
        """
        Calculates hand landmark stability across the recent temporal buffer.
        Returns 1.0 for perfect stability, lower values for high fluctuation.
        """
        if self.sequence_buffer.size() < 2:
            return 1.0

        seq = self.sequence_buffer.get_sequence()
        # Standard deviation across temporal sequence per landmark coordinate
        std_devs = np.std(seq, axis=0)
        mean_std = float(np.mean(std_devs))

        # Map mean standard deviation to 0.0 - 1.0 stability score
        # 0.0 std -> 1.0 stability; >= 0.1 std -> ~0.0 stability
        stability = max(0.0, min(1.0, 1.0 - (mean_std * 10.0)))
        return round(stability, 4)

    # --------------------------------------------------
    # Predict Gesture
    # --------------------------------------------------

    def predict(self, frame):

        start_time = time.perf_counter()

        # ----------------------------------------------
        # Detect Hands
        # ----------------------------------------------

        results = self.hand_detector.process(frame)

        # ----------------------------------------------
        # No Hand Detected
        # ----------------------------------------------

        if results is None or results.multi_hand_landmarks is None:
            self.sequence_buffer.clear()
            return PredictionResult(
                gesture="NO HAND DETECTED",
                confidence=0.0,
                model_version=self.prediction_service.model_manager.get_model_version(),
                inference_time_ms=0.0,
                landmarks=None
            )

        # ----------------------------------------------
        # Multiple Hands Detected
        # ----------------------------------------------

        if len(results.multi_hand_landmarks) > 1:
            self.sequence_buffer.clear()
            return PredictionResult(
                gesture="MULTIPLE HANDS DETECTED",
                confidence=0.0,
                model_version=self.prediction_service.model_manager.get_model_version(),
                inference_time_ms=0.0,
                landmarks=None
            )

        # ----------------------------------------------
        # Extract Hand Landmarks
        # ----------------------------------------------

        hand = results.multi_hand_landmarks[0]

        if len(hand.landmark) < 21:
            self.sequence_buffer.clear()
            return PredictionResult(
                gesture="INVALID LANDMARKS",
                confidence=0.0,
                model_version=self.prediction_service.model_manager.get_model_version(),
                inference_time_ms=0.0
            )

        landmarks = []
        for landmark in hand.landmark:
            landmarks.append([
                landmark.x,
                landmark.y,
                landmark.z
            ])

        # ----------------------------------------------
        # Preprocess Features
        # ----------------------------------------------

        feature_vector = self.preprocessor.preprocess(landmarks)

        # Add feature vector to temporal sequence buffer
        try:
            self.sequence_buffer.add_frame(feature_vector)
        except Exception:
            pass

        # ----------------------------------------------
        # Raw Model Prediction
        # ----------------------------------------------

        prediction = self.prediction_service.predict(feature_vector)

        # ----------------------------------------------
        # Calculate Inference Time
        # ----------------------------------------------

        inference_time = (time.perf_counter() - start_time) * 1000

        # ----------------------------------------------
        # Log Raw Prediction
        # ----------------------------------------------

        self.logger.log(
            prediction["gesture"],
            prediction["confidence"],
            prediction["model_version"],
            inference_time
        )

        # ----------------------------------------------
        # Return Raw Prediction (with landmark coords for frontend overlay)
        # landmarks are the raw normalized MediaPipe coords (x,y,z).
        # These are ONLY for visualization — the feature_vector sent to RF
        # is built from `landmarks` by the preprocessor above and is unchanged.
        # ----------------------------------------------

        raw_landmarks = [
            {"x": float(lm.x), "y": float(lm.y), "z": float(lm.z)}
            for lm in hand.landmark
        ]

        return PredictionResult(
            gesture=prediction["gesture"],
            confidence=prediction["confidence"],
            model_version=prediction["model_version"],
            inference_time_ms=inference_time,
            landmarks=raw_landmarks
        )