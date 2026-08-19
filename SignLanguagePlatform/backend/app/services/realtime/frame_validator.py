"""
FrameValidator -- evaluates one camera frame's detection state and returns
structured FACTS (not human-readable feedback strings).

The FeedbackEngine (see app/services/feedback/) is responsible for turning
these facts into human-readable messages. Keeping the two separate means
new validation checks can be added here without touching feedback wording,
and new/reworded feedback can be added without touching detection logic.

This module is intentionally detector-agnostic: it accepts whatever
landmark/visibility facts the caller already extracted (from MediaPipe
Hands / MediaPipe Pose, run client-side in the browser or server-side),
and does not itself run any model. That keeps it trivially unit-testable
without a real camera or MediaPipe installed.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

from app.services.realtime.config import HAND_CENTER_MARGIN, MIN_HAND_LANDMARK_VISIBILITY

HandLandmarks = Sequence[Sequence[float]]  # 21 x (x, y[, z])


@dataclass
class FrameValidationResult:
    valid: bool
    person_detected: bool
    hand_detected: bool
    hand_complete: bool
    body_visible: bool
    multiple_people: bool
    hand_centered: bool
    reason: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "valid": self.valid,
            "person_detected": self.person_detected,
            "hand_detected": self.hand_detected,
            "hand_complete": self.hand_complete,
            "body_visible": self.body_visible,
            "multiple_people": self.multiple_people,
            "hand_centered": self.hand_centered,
            "reason": self.reason,
        }


@dataclass
class FrameValidationInput:
    """Structured facts about a single frame, gathered upstream by the
    pose/hand detectors. All fields are optional/best-effort -- callers
    that only run MediaPipe Hands (no pose model) can leave the
    pose-related fields at their defaults and still get a useful result.
    """

    hand_landmarks: Optional[HandLandmarks] = None
    hand_detection_confidence: Optional[float] = None
    num_hands_detected: int = 0

    pose_landmarks: Optional[Sequence[Sequence[float]]] = None
    pose_visibility_scores: Optional[Sequence[float]] = None
    num_people_detected: int = 0

    # Indices (MediaPipe Pose convention) considered "upper body" for the
    # body-visibility check: shoulders + hips give a reasonable minimal
    # upper-body signal without requiring the full body in frame.
    upper_body_indices: Tuple[int, ...] = field(default_factory=lambda: (11, 12, 23, 24))
    upper_body_visibility_threshold: float = 0.5


class FrameValidator:
    """Stateless validator: one `validate()` call per frame."""

    def __init__(
        self,
        min_hand_landmark_visibility: float = MIN_HAND_LANDMARK_VISIBILITY,
        hand_center_margin: float = HAND_CENTER_MARGIN,
    ) -> None:
        self.min_hand_landmark_visibility = min_hand_landmark_visibility
        self.hand_center_margin = hand_center_margin

    def validate(self, frame_input: FrameValidationInput) -> FrameValidationResult:
        multiple_people = frame_input.num_people_detected > 1
        person_detected = frame_input.num_people_detected >= 1 or frame_input.hand_landmarks is not None

        hand_detected = frame_input.hand_landmarks is not None and frame_input.num_hands_detected >= 1
        hand_complete = hand_detected and self._is_hand_complete(frame_input.hand_landmarks)
        hand_centered = hand_detected and hand_complete and self._is_hand_centered(frame_input.hand_landmarks)

        body_visible = self._is_body_visible(frame_input)

        reason = self._first_failure_reason(
            multiple_people=multiple_people,
            person_detected=person_detected,
            hand_detected=hand_detected,
            hand_complete=hand_complete,
            hand_centered=hand_centered,
            body_visible=body_visible,
        )

        valid = reason is None

        return FrameValidationResult(
            valid=valid,
            person_detected=person_detected,
            hand_detected=hand_detected,
            hand_complete=hand_complete,
            body_visible=body_visible,
            multiple_people=multiple_people,
            hand_centered=hand_centered,
            reason=reason,
        )

    # ------------------------------------------------------------------ #
    @staticmethod
    def _first_failure_reason(
        *,
        multiple_people: bool,
        person_detected: bool,
        hand_detected: bool,
        hand_complete: bool,
        hand_centered: bool,
        body_visible: bool,
    ) -> Optional[str]:
        # Ordered by severity -- report the most fundamental problem first.
        if multiple_people:
            return "MULTIPLE_PEOPLE"
        if not person_detected:
            return "NO_PERSON"
        if not hand_detected:
            return "NO_HAND"
        if not hand_complete:
            return "PARTIAL_HAND"
        if not body_visible:
            return "BODY_NOT_VISIBLE"
        if not hand_centered:
            return "HAND_OFF_CENTER"
        return None

    def _is_hand_complete(self, hand_landmarks: HandLandmarks) -> bool:
        if hand_landmarks is None:
            return False
        if len(hand_landmarks) != 21:
            return False

        valid_points = 0
        for point in hand_landmarks:
            if len(point) < 2:
                continue
            x, y = point[0], point[1]
            if not (math.isfinite(x) and math.isfinite(y)):
                continue
            if 0.0 <= x <= 1.0 and 0.0 <= y <= 1.0:
                valid_points += 1

        visibility_ratio = valid_points / 21
        return visibility_ratio >= self.min_hand_landmark_visibility

    def _is_hand_centered(self, hand_landmarks: HandLandmarks) -> bool:
        xs = [p[0] for p in hand_landmarks]
        ys = [p[1] for p in hand_landmarks]
        centroid_x = sum(xs) / len(xs)
        centroid_y = sum(ys) / len(ys)
        margin = self.hand_center_margin
        return margin <= centroid_x <= (1 - margin) and margin <= centroid_y <= (1 - margin)

    @staticmethod
    def _is_body_visible(frame_input: FrameValidationInput) -> bool:
        # If no pose model was run at all, don't fail validation on this
        # check -- pose is optional infrastructure, not a hard requirement
        # for the hand-only classifier to function.
        if frame_input.pose_landmarks is None:
            return True

        if not frame_input.pose_visibility_scores:
            return True

        indices = frame_input.upper_body_indices
        threshold = frame_input.upper_body_visibility_threshold
        scores: List[float] = []
        for idx in indices:
            if idx < len(frame_input.pose_visibility_scores):
                scores.append(frame_input.pose_visibility_scores[idx])
        if not scores:
            return True
        visible_count = sum(1 for s in scores if s >= threshold)
        return visible_count >= max(1, len(scores) // 2)
