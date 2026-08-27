"""
Structured, state-driven feedback rules for the real-time pipeline.

This is additive to the existing FeedbackEngine (feedback_engine.py) --
that engine's `evaluate()` method (expected vs predicted label + landmark
finger-state hints, used by the manual single-frame "Check" flow and the
`/api/v1/feedback` endpoint) is UNCHANGED.

This module adds a second, rule-registry-based code path,
`evaluate_pipeline_state()`, used only by the new real-time stable-gesture
flow, which has much richer state available (frame validation facts,
stability score, timing, invalid/unstable frame counts) than a single
manual frame does.

Design goals (per mentor requirement #18):
  - Rules are small, independent classes implementing a common interface.
  - New rules can be added by appending to `DEFAULT_RULES` below WITHOUT
    modifying any existing rule class.
  - Every rule is triggered by real measured pipeline state -- never a
    random/hardcoded message unrelated to what actually happened.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Protocol


@dataclass
class FeedbackItem:
    code: str
    severity: str  # "info" | "warning" | "error"
    message: str

    def to_dict(self) -> dict:
        return {"code": self.code, "severity": self.severity, "message": self.message}


@dataclass
class PipelineFeedbackState:
    """Structured facts a rule can inspect. Every field is optional so
    rules can be evaluated with whatever the caller actually has."""

    # Frame validation facts (see frame_validator.py)
    person_detected: bool = True
    hand_detected: bool = True
    hand_complete: bool = True
    body_visible: bool = True
    multiple_people: bool = False
    hand_centered: bool = True

    # Stable-gesture-detector facts (see stable_gesture_detector.py)
    is_stable: bool = False
    stable_confidence: Optional[float] = None
    completion_time_seconds: Optional[float] = None
    unstable_frame_count: int = 0
    invalid_frame_count: int = 0

    # Scoring facts (see stability_scoring.py / assessment_scoring.py)
    gesture_stability_score: Optional[float] = None
    min_confidence_threshold: float = 0.55
    slow_gesture_threshold_seconds: float = 4.0
    low_stability_threshold: float = 55.0

    # Assessment outcome
    is_correct: Optional[bool] = None


class FeedbackRule(Protocol):
    """Every rule evaluates the structured state and, if it applies,
    returns a FeedbackItem. Rules are independent -- order in the
    registry only controls display order, not correctness."""

    def applies(self, state: PipelineFeedbackState) -> bool: ...

    def build(self, state: PipelineFeedbackState) -> FeedbackItem: ...


class NoPersonRule:
    def applies(self, state: PipelineFeedbackState) -> bool:
        return not state.person_detected

    def build(self, state: PipelineFeedbackState) -> FeedbackItem:
        return FeedbackItem(
            code="NO_PERSON",
            severity="error",
            message="No person detected. Please step into view of the camera.",
        )


class MultiplePeopleRule:
    def applies(self, state: PipelineFeedbackState) -> bool:
        return state.multiple_people

    def build(self, state: PipelineFeedbackState) -> FeedbackItem:
        return FeedbackItem(
            code="MULTIPLE_PEOPLE",
            severity="warning",
            message="Only one person should be present in the camera view.",
        )


class NoHandRule:
    def applies(self, state: PipelineFeedbackState) -> bool:
        return state.person_detected and not state.multiple_people and not state.hand_detected

    def build(self, state: PipelineFeedbackState) -> FeedbackItem:
        return FeedbackItem(
            code="NO_HAND",
            severity="error",
            message="Please show your hand clearly inside the camera frame.",
        )


class PartialHandRule:
    def applies(self, state: PipelineFeedbackState) -> bool:
        return state.hand_detected and not state.hand_complete

    def build(self, state: PipelineFeedbackState) -> FeedbackItem:
        return FeedbackItem(
            code="PARTIAL_HAND",
            severity="warning",
            message="Please keep your full hand visible.",
        )


class BodyNotVisibleRule:
    def applies(self, state: PipelineFeedbackState) -> bool:
        return state.hand_detected and state.hand_complete and not state.body_visible

    def build(self, state: PipelineFeedbackState) -> FeedbackItem:
        return FeedbackItem(
            code="BODY_NOT_VISIBLE",
            severity="warning",
            message="Please keep your upper body fully visible inside the camera frame.",
        )


class HandOffCenterRule:
    def applies(self, state: PipelineFeedbackState) -> bool:
        return (
            state.hand_detected
            and state.hand_complete
            and state.body_visible
            and not state.hand_centered
        )

    def build(self, state: PipelineFeedbackState) -> FeedbackItem:
        return FeedbackItem(
            code="HAND_OFF_CENTER",
            severity="info",
            message="Move your hand closer to the center of the frame.",
        )


class LowStabilityRule:
    def applies(self, state: PipelineFeedbackState) -> bool:
        return (
            state.gesture_stability_score is not None
            and state.gesture_stability_score < state.low_stability_threshold
        )

    def build(self, state: PipelineFeedbackState) -> FeedbackItem:
        return FeedbackItem(
            code="LOW_STABILITY",
            severity="warning",
            message="Keep your hand steady while holding the gesture.",
        )


class UnstablePredictionRule:
    def applies(self, state: PipelineFeedbackState) -> bool:
        return not state.is_stable and state.unstable_frame_count >= 3

    def build(self, state: PipelineFeedbackState) -> FeedbackItem:
        return FeedbackItem(
            code="UNSTABLE_PREDICTION",
            severity="info",
            message="Hold the gesture steady until the prediction stabilizes.",
        )


class SlowGestureRule:
    def applies(self, state: PipelineFeedbackState) -> bool:
        return (
            state.completion_time_seconds is not None
            and state.completion_time_seconds > state.slow_gesture_threshold_seconds
        )

    def build(self, state: PipelineFeedbackState) -> FeedbackItem:
        return FeedbackItem(
            code="SLOW_GESTURE",
            severity="info",
            message="Try forming the gesture more quickly and clearly.",
        )


class LowConfidenceRule:
    def applies(self, state: PipelineFeedbackState) -> bool:
        return (
            state.stable_confidence is not None
            and state.stable_confidence < state.min_confidence_threshold
        )

    def build(self, state: PipelineFeedbackState) -> FeedbackItem:
        return FeedbackItem(
            code="LOW_CONFIDENCE",
            severity="warning",
            message="Hold the gesture clearly until the model is confident.",
        )


class CorrectGestureRule:
    def applies(self, state: PipelineFeedbackState) -> bool:
        return state.is_correct is True

    def build(self, state: PipelineFeedbackState) -> FeedbackItem:
        confidence_pct = int(round((state.stable_confidence or 0.0) * 100))
        return FeedbackItem(
            code="CORRECT",
            severity="info",
            message=f"Great job! Recognized with {confidence_pct}% confidence.",
        )


class IncorrectGestureRule:
    def applies(self, state: PipelineFeedbackState) -> bool:
        return state.is_correct is False

    def build(self, state: PipelineFeedbackState) -> FeedbackItem:
        return FeedbackItem(
            code="INCORRECT",
            severity="warning",
            message="Not quite -- compare your handshape with the reference image and try again.",
        )


# Order matters only for display order. Add new rules here without
# touching any existing rule class above.
DEFAULT_RULES: List[FeedbackRule] = [
    NoPersonRule(),
    MultiplePeopleRule(),
    NoHandRule(),
    PartialHandRule(),
    BodyNotVisibleRule(),
    HandOffCenterRule(),
    LowStabilityRule(),
    UnstablePredictionRule(),
    SlowGestureRule(),
    LowConfidenceRule(),
    CorrectGestureRule(),
    IncorrectGestureRule(),
]


def evaluate_rules(state: PipelineFeedbackState, rules: Optional[List[FeedbackRule]] = None) -> List[FeedbackItem]:
    """Run every rule against the given state, returning all that apply."""
    active_rules = rules if rules is not None else DEFAULT_RULES
    return [rule.build(state) for rule in active_rules if rule.applies(state)]
