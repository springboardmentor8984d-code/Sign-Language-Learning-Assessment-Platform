"""
Server-side hand-landmark extraction using MediaPipe Hands.

Used when a client sends a raw image frame (base64) instead of already-
extracted landmarks -- e.g. a future mobile client, or the webcam capture
flow going through the backend instead of doing MediaPipe in the browser.
The browser-side path (LiveCameraTab.js) still extracts landmarks with
@mediapipe/hands directly in JS for zero round-trip latency; this class
covers the server-side fallback so `PredictionEngine.predict(frame)` works
end-to-end from a raw image alone, as required.
"""

from __future__ import annotations

import base64
import logging
from typing import List, Optional, Tuple

import cv2
import mediapipe as mp
import numpy as np

logger = logging.getLogger("asl_pipeline.landmark_extractor")


class HandNotDetectedError(Exception):
    """Raised when MediaPipe cannot find a hand in the given frame."""


class LandmarkExtractor:
    """Thin, reusable wrapper around MediaPipe Hands for single-frame inference."""

    def __init__(self, min_detection_confidence: float = 0.6) -> None:
        self._mp_hands = mp.solutions.hands
        self._hands = self._mp_hands.Hands(
            static_image_mode=True,
            max_num_hands=1,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=0.5,
        )

    def close(self) -> None:
        self._hands.close()

    @staticmethod
    def decode_base64_image(image_base64: str) -> np.ndarray:
        """Decode a base64 (optionally data-URL prefixed) image into a BGR numpy array."""
        if "," in image_base64 and image_base64.strip().startswith("data:"):
            image_base64 = image_base64.split(",", 1)[1]
        raw_bytes = base64.b64decode(image_base64)
        np_arr = np.frombuffer(raw_bytes, dtype=np.uint8)
        image_bgr = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        if image_bgr is None:
            raise ValueError("Could not decode image_base64 into a valid image.")
        return image_bgr

    def extract_from_bgr(self, image_bgr: np.ndarray) -> Tuple[List[Tuple[float, float, float]], str]:
        """Run MediaPipe on a BGR frame. Returns (21 landmarks, handedness label)."""
        image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
        results = self._hands.process(image_rgb)

        if not results.multi_hand_landmarks:
            raise HandNotDetectedError("No hand detected in the supplied frame.")

        hand_landmarks = results.multi_hand_landmarks[0]
        landmarks = [(lm.x, lm.y, lm.z) for lm in hand_landmarks.landmark]

        handedness = "Right"
        if results.multi_handedness:
            handedness = results.multi_handedness[0].classification[0].label

        return landmarks, handedness

    def extract_from_base64(
        self, image_base64: str
    ) -> Tuple[List[Tuple[float, float, float]], str]:
        image_bgr = self.decode_base64_image(image_base64)
        return self.extract_from_bgr(image_bgr)
