"""
HandTrackingProcessor
======================

Encapsulates all MediaPipe Hands logic in one reusable, class-based
engine so it can be:

1. Driven by the standalone OpenCV webcam script (backend/run_tracking.py)
2. Reused later inside FastAPI (e.g. for server-side frame scoring)
3. Unit tested independently of any camera / GUI code

This class does NOT open a camera itself -- it only processes frames
that are handed to it, which keeps it side-effect free and easy to test.
"""

from __future__ import annotations

import json
import math
import os
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Tuple

import cv2
import mediapipe as mp
import numpy as np

# Landmark indices for the "bonus feature": Thumb tip <-> Index tip distance
THUMB_TIP_ID = 4
INDEX_TIP_ID = 8


@dataclass
class HandLandmarkFrame:
    """A single processed frame's worth of hand-tracking results."""

    timestamp: str
    hand_count: int
    fps: float
    hands: List[List[Tuple[float, float, float]]] = field(default_factory=list)
    handedness: List[str] = field(default_factory=list)
    thumb_index_distance: Optional[float] = None

    def to_dict(self) -> dict:
        return {
            "timestamp": self.timestamp,
            "hand_count": self.hand_count,
            "fps": round(self.fps, 2),
            "hands": [
                {
                    "handedness": self.handedness[i] if i < len(self.handedness) else "Unknown",
                    "landmarks": [
                        {"id": lm_id, "x": round(x, 6), "y": round(y, 6), "z": round(z, 6)}
                        for lm_id, (x, y, z) in enumerate(hand)
                    ],
                }
                for i, hand in enumerate(self.hands)
            ],
            "thumb_index_distance": (
                round(self.thumb_index_distance, 6) if self.thumb_index_distance is not None else None
            ),
        }


class HandTrackingProcessor:
    """
    Thin, reusable wrapper around `mediapipe.solutions.hands.Hands`.

    Usage:
        processor = HandTrackingProcessor()
        annotated_frame, result = processor.process_frame(frame)
        processor.close()
    """

    def __init__(
        self,
        static_image_mode: bool = False,
        max_num_hands: int = 2,
        min_detection_confidence: float = 0.6,
        min_tracking_confidence: float = 0.6,
    ) -> None:
        self._mp_hands = mp.solutions.hands
        self._mp_drawing = mp.solutions.drawing_utils
        self._mp_styles = mp.solutions.drawing_styles

        self.hands = self._mp_hands.Hands(
            static_image_mode=static_image_mode,
            max_num_hands=max_num_hands,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence,
        )

        self._prev_time = time.perf_counter()

    # ------------------------------------------------------------------
    # Core frame processing
    # ------------------------------------------------------------------
    def process_frame(self, frame_bgr: np.ndarray) -> Tuple[np.ndarray, HandLandmarkFrame]:
        """
        Run MediaPipe Hands on a single BGR frame (as returned by
        cv2.VideoCapture.read()), draw overlays, and return both the
        annotated frame and a structured HandLandmarkFrame result.
        """
        # FPS calculation
        now = time.perf_counter()
        delta = now - self._prev_time
        fps = 1.0 / delta if delta > 0 else 0.0
        self._prev_time = now

        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        results = self.hands.process(rgb)
        rgb.flags.writeable = True

        annotated = frame_bgr.copy()
        h, w = annotated.shape[:2]

        hand_count = 0
        all_hand_landmarks: List[List[Tuple[float, float, float]]] = []
        handedness_labels: List[str] = []
        thumb_index_distance: Optional[float] = None

        if results.multi_hand_landmarks:
            hand_count = len(results.multi_hand_landmarks)

            for idx, hand_landmarks in enumerate(results.multi_hand_landmarks):
                # Draw the 21-point skeleton + connections
                self._mp_drawing.draw_landmarks(
                    annotated,
                    hand_landmarks,
                    self._mp_hands.HAND_CONNECTIONS,
                    self._mp_styles.get_default_hand_landmarks_style(),
                    self._mp_styles.get_default_hand_connections_style(),
                )

                # Extract normalized (x, y, z) for all 21 landmarks
                coords = [(lm.x, lm.y, lm.z) for lm in hand_landmarks.landmark]
                all_hand_landmarks.append(coords)

                # Console print of raw X, Y, Z per landmark (requirement #2)
                print(f"--- Hand {idx} ({len(coords)} landmarks) ---")
                for lm_id, (x, y, z) in enumerate(coords):
                    print(f"  Landmark {lm_id:>2}: X={x:.4f}  Y={y:.4f}  Z={z:.4f}")

                # Handedness label ("Left"/"Right") if available
                label = "Unknown"
                if results.multi_handedness and idx < len(results.multi_handedness):
                    label = results.multi_handedness[idx].classification[0].label
                handedness_labels.append(label)

                # Bonus: thumb-tip <-> index-tip Euclidean distance, drawn live
                thumb = hand_landmarks.landmark[THUMB_TIP_ID]
                index = hand_landmarks.landmark[INDEX_TIP_ID]
                thumb_index_distance = self.euclidean_distance(
                    (thumb.x, thumb.y, thumb.z), (index.x, index.y, index.z)
                )

                thumb_px = (int(thumb.x * w), int(thumb.y * h))
                index_px = (int(index.x * w), int(index.y * h))
                cv2.line(annotated, thumb_px, index_px, (255, 0, 255), 2)
                mid_point = ((thumb_px[0] + index_px[0]) // 2, (thumb_px[1] + index_px[1]) // 2)
                cv2.circle(annotated, mid_point, 5, (255, 0, 255), -1)
                cv2.putText(
                    annotated,
                    f"Pinch: {thumb_index_distance:.3f}",
                    (mid_point[0] + 10, mid_point[1]),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (255, 0, 255),
                    2,
                )

        # Overlays: FPS + hand counter / "No Hand Detected"
        cv2.putText(
            annotated, f"FPS: {fps:.1f}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2
        )
        if hand_count == 0:
            cv2.putText(
                annotated,
                "No Hand Detected",
                (10, 65),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 0, 255),
                2,
            )
        else:
            cv2.putText(
                annotated,
                f"Hands Detected: {hand_count}",
                (10, 65),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.8,
                (0, 255, 255),
                2,
            )

        result = HandLandmarkFrame(
            timestamp=datetime.utcnow().isoformat(),
            hand_count=hand_count,
            fps=fps,
            hands=all_hand_landmarks,
            handedness=handedness_labels,
            thumb_index_distance=thumb_index_distance,
        )

        return annotated, result

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------
    @staticmethod
    def euclidean_distance(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> float:
        """Euclidean distance between two normalized (x, y, z) landmark points."""
        return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2)

    @staticmethod
    def save_capture(result: HandLandmarkFrame, output_dir: str) -> str:
        """
        Serialize a HandLandmarkFrame to a timestamped JSON file inside
        `output_dir` (creating it if needed). Returns the saved file path.
        """
        os.makedirs(output_dir, exist_ok=True)
        safe_ts = result.timestamp.replace(":", "-").replace(".", "-")
        filename = f"capture_{safe_ts}.json"
        filepath = os.path.join(output_dir, filename)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(result.to_dict(), f, indent=2)

        return filepath

    def close(self) -> None:
        self.hands.close()
