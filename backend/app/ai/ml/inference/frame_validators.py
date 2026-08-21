"""
frame_validators.py
----------------------
Task 1: Pose & Hand Detection + Frame Validation.

Combines three MediaPipe models to validate each incoming frame before
it's allowed into the recognition pipeline:

  - Face Detection: MediaPipe's Pose solution only tracks ONE person by
    design, so it can't tell us "how many people are in frame." Face
    Detection DOES support multiple faces, so we use face count to
    detect "no person" (0 faces) and "multiple people" (>1 faces).
  - Pose: checks whether the learner's shoulders are visible and
    within frame, to catch "partial body visibility."
  - Hands: the existing hand landmark detector, used to catch
    "no hand detected" and "partial hand visibility" (a hand that's
    only partly inside the frame).

This is a real engineering trade-off worth naming: running three
MediaPipe models per frame is heavier than running one. For a student
project this is acceptable; a production system would likely combine
person-presence and hand-presence into fewer passes.
"""

import logging

import cv2
import mediapipe as mp

from app.ai.utils.frame_ops import downscale_for_ai

logger = logging.getLogger(__name__)

# Landmarks used to judge upper-body visibility. Only the shoulders -
# a typical laptop/desk webcam almost never frames a seated person's
# hips, so requiring them (as an earlier version of this check did)
# made "partial_body" fire constantly for completely normal setups.
_POSE_VISIBILITY_LANDMARKS = [11, 12]  # left shoulder, right shoulder
_POSE_VISIBILITY_THRESHOLD = 0.3
_MIN_VISIBLE_POSE_LANDMARKS = 1  # at least one shoulder clearly in frame

_HAND_EDGE_MARGIN = 0.03  # landmarks closer than this to the frame edge count as "partial"


class FrameValidators:
    """Holds long-lived MediaPipe model instances (expensive to create per-frame)."""

    def __init__(self):
        self.face_detector = mp.solutions.face_detection.FaceDetection(
            model_selection=0, min_detection_confidence=0.5
        )
        self.hands_detector = mp.solutions.hands.Hands(
            static_image_mode=False, max_num_hands=1, min_detection_confidence=0.5
        )

        # Pose downloads its model file on first use - if that fails (e.g. no
        # internet, a restrictive firewall), don't take down the whole
        # pipeline. The "partial body visibility" check is simply skipped
        # in that case; everything else keeps working.
        try:
            self.pose_detector = mp.solutions.pose.Pose(
                static_image_mode=False, model_complexity=0, min_detection_confidence=0.5
            )
        except Exception as e:
            logger.warning("Pose model unavailable, skipping body-visibility checks: %s", e)
            self.pose_detector = None

    def validate(self, frame, check_person_pose: bool = True) -> dict:
        """
        Returns:
          {
            "status": "ok" | "no_person" | "multiple_people" | "partial_body"
                       | "no_hand" | "partial_hand",
            "raw_landmarks": [63 floats] or None,
            "hand_center": (x, y) normalized, or None,
          }
        Checks run cheapest-and-most-fundamental first, stopping at the
        first failure - no point checking hand visibility if there's no
        person in frame at all.

        Phase 5.1 (performance): `check_person_pose=False` skips the face
        + pose passes entirely and goes straight to hand detection. This
        is for callers (RealtimeGestureSession) that already confirmed a
        valid single person on a recent frame and want to save the cost
        of re-running two extra MediaPipe models on every single frame.
        Hand detection still runs on every frame regardless, so if the
        person leaves frame or a hand disappears, that's still caught
        immediately (within one frame) via "no_hand" - only the specific
        no_person/multiple_people/partial_body distinctions lag by up to
        PERSON_VALIDATION_INTERVAL frames when this is False. The caller
        is responsible for periodically calling with True again.
        """
        frame = downscale_for_ai(frame)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        if check_person_pose:
            # 1. How many people are in frame?
            face_results = self.face_detector.process(rgb)
            num_faces = len(face_results.detections) if face_results.detections else 0
            if num_faces == 0:
                return {"status": "no_person", "raw_landmarks": None, "hand_center": None}
            if num_faces > 1:
                return {"status": "multiple_people", "raw_landmarks": None, "hand_center": None}

            # 2. Is the upper body sufficiently visible?
            if self.pose_detector is not None:
                pose_results = self.pose_detector.process(rgb)
                if pose_results.pose_landmarks:
                    visible_count = sum(
                        1 for idx in _POSE_VISIBILITY_LANDMARKS
                        if pose_results.pose_landmarks.landmark[idx].visibility >= _POSE_VISIBILITY_THRESHOLD
                    )
                    if visible_count < _MIN_VISIBLE_POSE_LANDMARKS:
                        return {"status": "partial_body", "raw_landmarks": None, "hand_center": None}
                # If pose_landmarks is None entirely, we already know a face is visible (step 1),
                # so we don't hard-fail here - a tightly cropped frame can still have a valid hand.

        # 3. Is a hand visible, and fully inside the frame?
        hand_results = self.hands_detector.process(rgb)
        if not hand_results.multi_hand_landmarks:
            return {"status": "no_hand", "raw_landmarks": None, "hand_center": None}

        hand_landmarks = hand_results.multi_hand_landmarks[0]
        xs = [lm.x for lm in hand_landmarks.landmark]
        ys = [lm.y for lm in hand_landmarks.landmark]
        near_edge = (
            min(xs) < _HAND_EDGE_MARGIN or max(xs) > 1 - _HAND_EDGE_MARGIN
            or min(ys) < _HAND_EDGE_MARGIN or max(ys) > 1 - _HAND_EDGE_MARGIN
        )
        if near_edge:
            return {"status": "partial_hand", "raw_landmarks": None, "hand_center": None}

        flat_values = []
        for lm in hand_landmarks.landmark:
            flat_values.extend([lm.x, lm.y, lm.z])

        hand_center = (sum(xs) / len(xs), sum(ys) / len(ys))
        return {"status": "ok", "raw_landmarks": flat_values, "hand_center": hand_center}

    def close(self):
        self.face_detector.close()
        if self.pose_detector is not None:
            self.pose_detector.close()
        self.hands_detector.close()
