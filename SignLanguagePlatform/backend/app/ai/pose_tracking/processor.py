"""
PoseTrackingProcessor
======================

Thin, reusable wrapper around `mediapipe.solutions.pose.Pose`, mirroring
the existing `HandTrackingProcessor` (app/ai/hand_tracking/processor.py)
in structure and conventions.

IMPORTANT -- this class exists purely for:
  1. Optional server-side pose visualization/testing.
  2. Body/upper-body visibility + person-presence validation facts fed
     into FrameValidator (frame_validator.py).
  3. Future extensibility (movement/position-based assessment).

Pose output from this class is NEVER concatenated with hand landmarks and
NEVER sent into the existing hand-only ASL classifier. See
app/services/prediction/engine.py -- that pipeline's input contract is
untouched.

In production the browser runs MediaPipe Pose directly (zero round-trip
latency, same pattern as the existing browser-side MediaPipe Hands use in
useHandTracking.js); this server-side class is the equivalent fallback
path for a raw-frame client, and is what backend tests exercise.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Tuple

import cv2
import mediapipe as mp
import numpy as np

# A minimal, well-known subset of MediaPipe Pose's 33 landmarks used for
# upper-body visibility checks (shoulders + hips). See
# https://developers.google.com/mediapipe/solutions/vision/pose_landmarker
LEFT_SHOULDER = 11
RIGHT_SHOULDER = 12
LEFT_HIP = 23
RIGHT_HIP = 24
UPPER_BODY_INDICES: Tuple[int, ...] = (LEFT_SHOULDER, RIGHT_SHOULDER, LEFT_HIP, RIGHT_HIP)


@dataclass
class PoseFrameResult:
    """A single processed frame's worth of pose-tracking results."""

    timestamp: str
    person_detected: bool
    landmarks: List[Tuple[float, float, float]] = field(default_factory=list)
    visibility: List[float] = field(default_factory=list)
    fps: float = 0.0

    def upper_body_visible(self, threshold: float = 0.5) -> bool:
        if not self.person_detected or not self.visibility:
            return False
        scores = [
            self.visibility[i] for i in UPPER_BODY_INDICES if i < len(self.visibility)
        ]
        if not scores:
            return False
        visible_count = sum(1 for s in scores if s >= threshold)
        return visible_count >= max(1, len(scores) // 2)

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "person_detected": self.person_detected,
            "fps": round(self.fps, 2),
            "landmarks": [
                {"id": i, "x": round(x, 6), "y": round(y, 6), "z": round(z, 6)}
                for i, (x, y, z) in enumerate(self.landmarks)
            ],
            "visibility": [round(v, 4) for v in self.visibility],
            "upper_body_visible": self.upper_body_visible(),
        }


class PoseTrackingProcessor:
    """
    Usage:
        processor = PoseTrackingProcessor()
        annotated_frame, result = processor.process_frame(frame)
        processor.close()
    """

    def __init__(
        self,
        static_image_mode: bool = False,
        model_complexity: int = 1,
        min_detection_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
    ) -> None:
        self._mp_pose = mp.solutions.pose
        self._mp_drawing = mp.solutions.drawing_utils
        self._mp_styles = mp.solutions.drawing_styles

        self.pose = self._mp_pose.Pose(
            static_image_mode=static_image_mode,
            model_complexity=model_complexity,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )
        self._prev_time = time.perf_counter()

    def process_frame(
        self, frame_bgr: np.ndarray, draw_overlay: bool = True
    ) -> Tuple[np.ndarray, PoseFrameResult]:
        now = time.perf_counter()
        delta = now - self._prev_time
        fps = 1.0 / delta if delta > 0 else 0.0
        self._prev_time = now

        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        results = self.pose.process(rgb)
        rgb.flags.writeable = True

        annotated = frame_bgr.copy()
        person_detected = results.pose_landmarks is not None
        landmarks: List[Tuple[float, float, float]] = []
        visibility: List[float] = []

        if person_detected:
            for lm in results.pose_landmarks.landmark:
                landmarks.append((lm.x, lm.y, lm.z))
                visibility.append(lm.visibility)

            if draw_overlay:
                self._mp_drawing.draw_landmarks(
                    annotated,
                    results.pose_landmarks,
                    self._mp_pose.POSE_CONNECTIONS,
                    landmark_drawing_spec=self._mp_styles.get_default_pose_landmarks_style(),
                )

        result = PoseFrameResult(
            timestamp=datetime.utcnow().isoformat(),
            person_detected=person_detected,
            landmarks=landmarks,
            visibility=visibility,
            fps=fps,
        )
        return annotated, result

    def close(self) -> None:
        self.pose.close()
