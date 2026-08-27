"""
StableGestureDetector -- turns a stream of noisy, per-frame predictions
into a single "accepted" gesture event, using a small state machine:

    IDLE -> COLLECTING -> STABLE -> ACCEPTED -> COOLDOWN -> COLLECTING (or IDLE)

Why this exists: the raw per-frame classifier output flickers (A, A, A, B,
A, ...). Without this module, holding a handshape for a few seconds would
either (a) never be scored because a single frame is unstable, or (b) be
scored dozens of times because every held frame looks "correct" on its
own. This module solves both problems:

  * A prediction is only ACCEPTED once the SAME label has appeared for
    `stable_frame_threshold` consecutive frames (configurable).
  * After acceptance, the detector enters COOLDOWN and will not accept
    another gesture until the held gesture changes/releases for
    `cooldown_release_frames` consecutive frames -- so holding "A" for
    100 frames produces exactly one accepted attempt, not twenty.

This module has no dependency on MediaPipe, FastAPI, or the database --
it only reasons about (label, confidence, frame_valid) tuples, which makes
it trivial to unit test with a synthetic frame stream.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional

from app.services.realtime.config import (
    COOLDOWN_RELEASE_FRAMES,
    MIN_STABLE_FRAME_CONFIDENCE,
    STABLE_FRAME_THRESHOLD,
)


class GestureState(str, Enum):
    IDLE = "IDLE"
    COLLECTING = "COLLECTING"
    STABLE = "STABLE"
    ACCEPTED = "ACCEPTED"
    COOLDOWN = "COOLDOWN"


@dataclass
class StableDetectionEvent:
    """Returned from every `push()` call describing what just happened."""

    state: GestureState
    accepted: bool
    label: Optional[str] = None
    stable_confidence: Optional[float] = None
    consecutive_agreement: int = 0
    unstable_frame_count: int = 0
    invalid_frame_count: int = 0
    completion_time_seconds: Optional[float] = None
    confidence_samples: List[float] = field(default_factory=list)


class StableGestureDetector:
    """One instance per in-progress practice attempt / camera session.

    Call `push(label, confidence, frame_valid)` once per processed frame.
    """

    def __init__(
        self,
        stable_frame_threshold: int = STABLE_FRAME_THRESHOLD,
        cooldown_release_frames: int = COOLDOWN_RELEASE_FRAMES,
        min_confidence: float = MIN_STABLE_FRAME_CONFIDENCE,
        clock=time.monotonic,
    ) -> None:
        if stable_frame_threshold < 1:
            raise ValueError("stable_frame_threshold must be >= 1")
        self.stable_frame_threshold = stable_frame_threshold
        self.cooldown_release_frames = cooldown_release_frames
        self.min_confidence = min_confidence
        self._clock = clock

        self.state = GestureState.IDLE
        self._current_label: Optional[str] = None
        self._agreement_count = 0
        self._confidence_samples: List[float] = []
        self._unstable_frame_count = 0
        self._invalid_frame_count = 0
        self._collection_started_at: Optional[float] = None
        self._cooldown_release_count = 0
        self._last_accepted_label: Optional[str] = None

    def reset(self) -> None:
        self.state = GestureState.IDLE
        self._current_label = None
        self._agreement_count = 0
        self._confidence_samples = []
        self._unstable_frame_count = 0
        self._invalid_frame_count = 0
        self._collection_started_at = None
        self._cooldown_release_count = 0
        self._last_accepted_label = None

    def push(
        self,
        label: Optional[str],
        confidence: float = 0.0,
        frame_valid: bool = True,
    ) -> StableDetectionEvent:
        now = self._clock()

        if not frame_valid or label is None:
            self._invalid_frame_count += 1
            if self.state == GestureState.COOLDOWN:
                self._cooldown_release_count += 1
                if self._cooldown_release_count >= self.cooldown_release_frames:
                    self._enter_idle()
            else:
                self._soft_reset_collection()
            return self._event(accepted=False)

        if self.state == GestureState.COOLDOWN:
            # Gesture must change (or become invalid, handled above) before
            # we start collecting again.
            if label == self._last_accepted_label:
                self._cooldown_release_count = 0
                return self._event(accepted=False)
            self._cooldown_release_count += 1
            if self._cooldown_release_count < self.cooldown_release_frames:
                return self._event(accepted=False)
            self._enter_idle()
            # fall through to start collecting the new label immediately

        if confidence < self.min_confidence:
            self._unstable_frame_count += 1
            self._soft_reset_collection()
            return self._event(accepted=False)

        if label != self._current_label:
            # Gesture changed mid-collection -- restart the count, but
            # this frame itself is the first of the new run.
            if self._current_label is not None:
                self._unstable_frame_count += 1
            self._current_label = label
            self._agreement_count = 1
            self._confidence_samples = [confidence]
            self._collection_started_at = now
            self.state = GestureState.COLLECTING
            return self._event(accepted=False)

        # Same label as before -- increment agreement.
        self._agreement_count += 1
        self._confidence_samples.append(confidence)
        if self._collection_started_at is None:
            self._collection_started_at = now

        if self._agreement_count >= self.stable_frame_threshold:
            self.state = GestureState.STABLE
            return self._accept(now)

        self.state = GestureState.COLLECTING
        return self._event(accepted=False)

    # ------------------------------------------------------------------ #
    def _accept(self, now: float) -> StableDetectionEvent:
        stable_confidence = (
            sum(self._confidence_samples) / len(self._confidence_samples)
            if self._confidence_samples
            else 0.0
        )
        completion_time = (
            (now - self._collection_started_at) if self._collection_started_at is not None else None
        )
        event = StableDetectionEvent(
            state=GestureState.ACCEPTED,
            accepted=True,
            label=self._current_label,
            stable_confidence=stable_confidence,
            consecutive_agreement=self._agreement_count,
            unstable_frame_count=self._unstable_frame_count,
            invalid_frame_count=self._invalid_frame_count,
            completion_time_seconds=completion_time,
            confidence_samples=list(self._confidence_samples),
        )
        self._last_accepted_label = self._current_label
        self.state = GestureState.COOLDOWN
        self._cooldown_release_count = 0
        self._current_label = None
        self._agreement_count = 0
        self._confidence_samples = []
        self._unstable_frame_count = 0
        self._invalid_frame_count = 0
        self._collection_started_at = None
        return event

    def _soft_reset_collection(self) -> None:
        # Used for an invalid/low-confidence frame that ISN'T severe
        # enough to blow away collection progress entirely -- keeps
        # `_current_label` so a brief blink doesn't force a full restart,
        # but does NOT increment agreement either.
        if self.state == GestureState.COLLECTING and self._current_label is None:
            self.state = GestureState.IDLE

    def _enter_idle(self) -> None:
        self.state = GestureState.IDLE
        self._current_label = None
        self._agreement_count = 0
        self._confidence_samples = []
        self._collection_started_at = None
        self._cooldown_release_count = 0

    def _event(self, accepted: bool) -> StableDetectionEvent:
        return StableDetectionEvent(
            state=self.state,
            accepted=accepted,
            label=self._current_label,
            stable_confidence=None,
            consecutive_agreement=self._agreement_count,
            unstable_frame_count=self._unstable_frame_count,
            invalid_frame_count=self._invalid_frame_count,
            completion_time_seconds=None,
            confidence_samples=list(self._confidence_samples),
        )
