"""
FeedbackEngine -- rule-based, extensible corrective feedback.

Compares (expected label, predicted label, landmarks) and returns a list of
short, actionable messages such as "Straighten your index finger" or
"Palm should face the camera more directly".

Extending this engine:
  - Add a new letter's handshape to `EXPECTED_FINGER_STATE` in rules.py to
    get automatic per-finger hints for it.
  - Add a new look-alike pair to `CONFUSION_HINTS` in rules.py for a
    targeted hint on a specific mix-up.
  - Add a new method `_rule_xxx()` below and call it from `evaluate()` for
    any rule that isn't landmark/finger-state based (e.g. a future
    orientation or motion rule for WLASL words).
"""

from __future__ import annotations

import logging
from typing import List, Optional, Sequence

from app.services.prediction.feature_engineering import compute_engineered_features
from app.services.feedback.rules import (
    CONFUSION_HINTS,
    EXPECTED_FINGER_STATE,
    FINGER_DISPLAY_NAME,
    FINGER_TIP_DISTANCE_FEATURE,
    GENERIC_HINTS,
)
from app.services.feedback.realtime_rules import (
    DEFAULT_RULES,
    FeedbackItem,
    FeedbackRule,
    PipelineFeedbackState,
    evaluate_rules,
)

logger = logging.getLogger("asl_pipeline.feedback")

# Heuristic thresholds on the normalized wrist->fingertip distance feature.
# Values are normalized by the training pipeline's scale-normalization step
# (see feature_engineering.py), so they're roughly comparable across users.
EXTENDED_THRESHOLD = 0.9
CURLED_THRESHOLD = 0.6


class FeedbackEngine:
    def evaluate(
        self,
        expected_label: str,
        predicted_label: str,
        confidence: float,
        landmarks: Optional[Sequence[Sequence[float]]] = None,
    ) -> List[str]:
        expected_label = expected_label.strip().upper()
        predicted_label = predicted_label.strip().upper()
        is_correct = expected_label == predicted_label

        if is_correct:
            return [self._rule_correct(confidence)]

        messages: List[str] = []

        confusion_hint = self._rule_confusion(expected_label, predicted_label)
        if confusion_hint:
            messages.append(confusion_hint)

        if landmarks is not None:
            finger_hints = self._rule_finger_state(expected_label, landmarks)
            messages.extend(finger_hints)

        if not messages:
            messages.append(
                f"Not quite -- you signed something closer to '{predicted_label}'. "
                f"Compare your handshape with the reference image for '{expected_label}'."
            )
            messages.append(GENERIC_HINTS[hash(expected_label) % len(GENERIC_HINTS)])

        return messages

    # ------------------------------------------------------------------ #
    # Individual rules
    # ------------------------------------------------------------------ #
    @staticmethod
    def _rule_correct(confidence: float) -> str:
        if confidence >= 0.9:
            return "Great job! That handshape was clear and confident."
        return "Correct! Try to hold the shape a little steadier for even higher confidence."

    @staticmethod
    def _rule_confusion(expected_label: str, predicted_label: str) -> Optional[str]:
        return CONFUSION_HINTS.get((expected_label, predicted_label))

    def _rule_finger_state(
        self, expected_label: str, landmarks: Sequence[Sequence[float]]
    ) -> List[str]:
        expected_state = EXPECTED_FINGER_STATE.get(expected_label)
        if not expected_state:
            return []

        try:
            features = compute_engineered_features(landmarks)
        except Exception:  # pragma: no cover - defensive, feedback must never crash the request
            logger.exception("Feedback engine could not compute features for finger-state rule")
            return []

        hints: List[str] = []
        for finger, expected in expected_state.items():
            feature_name = FINGER_TIP_DISTANCE_FEATURE[finger]
            value = features.get(feature_name)
            if value is None:
                continue

            actual_state = "extended" if value >= EXTENDED_THRESHOLD else (
                "curled" if value <= CURLED_THRESHOLD else None
            )
            if actual_state is None or actual_state == expected:
                continue

            display = FINGER_DISPLAY_NAME[finger]
            if expected == "extended":
                hints.append(f"Straighten your {display} more.")
            else:
                hints.append(f"Curl your {display} in more.")

        return hints

    # ------------------------------------------------------------------ #
    # Real-time pipeline feedback (additive -- does not affect evaluate())
    # ------------------------------------------------------------------ #
    def evaluate_pipeline_state(
        self,
        state: PipelineFeedbackState,
        rules: Optional[List[FeedbackRule]] = None,
    ) -> List[FeedbackItem]:
        """
        Rule-registry based feedback for the real-time stable-gesture
        pipeline. Every returned item is triggered by real, measured
        pipeline state (frame validation facts, stability score, timing,
        confidence, correctness) -- see realtime_rules.py for each rule.

        New rules can be added to `app/services/feedback/realtime_rules.py`
        (DEFAULT_RULES) without modifying this method or any existing rule.
        """
        return evaluate_rules(state, rules or DEFAULT_RULES)
