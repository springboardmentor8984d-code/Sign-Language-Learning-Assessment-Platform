"""
Per-attempt scoring helpers used by the extended Assessment Engine.

Two scores are produced here, both distinct from the SRS's separate,
higher-level "Learning Performance Score" (Gesture Accuracy 40% /
Assessment Performance 25% / Lesson Completion 15% / Practice Consistency
10% / Skill Improvement Rate 10%), which remains owned by the analytics
layer and is NOT computed here:

  1. hand_shape_score (0-100): derived from the *actual* classifier
     evidence already produced by the existing PredictionEngine -- we do
     NOT invent a second model. If the attempt was correct, this is the
     model's own confidence for the correct label; if incorrect, it's
     how much probability mass the model still placed on the expected
     label (i.e. "how close was the handshape"), scaled down since it
     was ultimately wrong.

  2. overall_assessment_score (0-100): a transparent, configurable
     weighted combination of hand-shape correctness, confidence, timing,
     and stability. Weights live in app/services/realtime/config.py and
     are documented there -- nothing here is a hardcoded magic number.
"""

from __future__ import annotations

from typing import Dict, Optional

from app.services.realtime.config import (
    CONFIDENCE_WEIGHT,
    HAND_SHAPE_WEIGHT,
    STABILITY_WEIGHT,
    TIMING_IDEAL_SECONDS,
    TIMING_MAX_SECONDS,
    TIMING_WEIGHT,
)


def compute_hand_shape_score(
    is_correct: bool,
    stable_confidence: float,
    expected_label_probability: Optional[float] = None,
) -> float:
    """0-100 score reflecting how correct the actual hand shape was,
    using real evidence from the existing classifier -- never a fabricated
    value.

    - Correct attempt: hand_shape_score = stable_confidence * 100
      (the model was confident AND right).
    - Incorrect attempt: hand_shape_score = expected_label_probability * 100
      if available (how much probability the model still assigned to the
      correct label, i.e. "how close" the shape was), otherwise 0 -- we
      never guess a value we don't have evidence for.
    """
    if is_correct:
        return max(0.0, min(100.0, stable_confidence * 100.0))
    if expected_label_probability is not None:
        return max(0.0, min(100.0, expected_label_probability * 100.0))
    return 0.0


def compute_timing_score(
    completion_time_seconds: Optional[float],
    ideal_seconds: float = TIMING_IDEAL_SECONDS,
    max_seconds: float = TIMING_MAX_SECONDS,
) -> float:
    """0-100 score: full marks at/under `ideal_seconds`, linearly decaying
    to 0 at `max_seconds`. Gesture completion time (state-machine driven),
    NOT inference latency -- see stable_gesture_detector.py."""
    if completion_time_seconds is None:
        return 100.0
    if completion_time_seconds <= ideal_seconds:
        return 100.0
    if completion_time_seconds >= max_seconds:
        return 0.0
    span = max_seconds - ideal_seconds
    if span <= 0:
        return 100.0
    fraction_over = (completion_time_seconds - ideal_seconds) / span
    return max(0.0, min(100.0, 100.0 * (1.0 - fraction_over)))


def compute_overall_assessment_score(
    hand_shape_score: float,
    stable_confidence: float,
    timing_score: float,
    gesture_stability_score: float,
) -> float:
    """Weighted combination -- see module docstring + config.py for the
    documented, configurable weights (must sum to 1.0, enforced in config.py)."""
    confidence_component = max(0.0, min(100.0, stable_confidence * 100.0))
    score = (
        HAND_SHAPE_WEIGHT * hand_shape_score
        + CONFIDENCE_WEIGHT * confidence_component
        + TIMING_WEIGHT * timing_score
        + STABILITY_WEIGHT * gesture_stability_score
    )
    return max(0.0, min(100.0, score))


def score_breakdown(
    is_correct: bool,
    stable_confidence: float,
    completion_time_seconds: Optional[float],
    gesture_stability_score: float,
    expected_label_probability: Optional[float] = None,
) -> Dict[str, float]:
    """Convenience helper returning every component score at once, used by
    the Assessment Engine so callers don't have to re-derive each piece."""
    hand_shape_score = compute_hand_shape_score(
        is_correct=is_correct,
        stable_confidence=stable_confidence,
        expected_label_probability=expected_label_probability,
    )
    timing_score = compute_timing_score(completion_time_seconds)
    overall = compute_overall_assessment_score(
        hand_shape_score=hand_shape_score,
        stable_confidence=stable_confidence,
        timing_score=timing_score,
        gesture_stability_score=gesture_stability_score,
    )
    return {
        "hand_shape_score": hand_shape_score,
        "timing_score": timing_score,
        "overall_assessment_score": overall,
    }
