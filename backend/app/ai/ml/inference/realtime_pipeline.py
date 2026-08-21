"""
realtime_pipeline.py
-----------------------
Task 1: Temporal Buffer + Stable Gesture Detection + Inference Engine
wiring, per practice session.

This is the "infrastructure any future sequence model can plug into":
RealtimeGestureSession keeps a rolling Temporal Buffer of the last N
landmark vectors (for a future LSTM/GRU/Transformer, per the earlier
architecture design), and separately tracks the last few raw
per-frame CLASSIFIER predictions to decide when a prediction is
"stable" (unchanged for a configurable number of consecutive valid
frames) rather than accepting whatever the single-frame classifier
says on every individual frame.

One RealtimeGestureSession exists per practice session_id, created on
/practice/start and discarded on /practice/{id}/end (in-memory - this
is ephemeral runtime state, not something that needs to survive a
server restart).
"""

import logging
import statistics
import time
from collections import deque
from dataclasses import dataclass, field

from app.ai.ml.inference.frame_validators import FrameValidators
from app.ai.ml.inference.model_loader import load_latest_model
from app.ai.ml.preprocessing.normalization import NUM_LANDMARKS, normalize_row
from app.core.config import settings

logger = logging.getLogger(__name__)

# Defaults now come from centralized config (backend/app/core/config.py);
# these module-level constants remain only as fallback/documentation of
# what the spec originally called for, and for anyone importing them
# directly in tests.
DEFAULT_BUFFER_SIZE = settings.TEMPORAL_BUFFER_SIZE      # "20-30 frames" per the spec
DEFAULT_STABILITY_FRAMES = settings.STABILITY_FRAME_COUNT
DEFAULT_CONFIDENCE_THRESHOLD = settings.CONFIDENCE_THRESHOLD
CENTER_MARGIN = 0.25              # how far from center counts as "off-center" (for feedback)
STATS_LOG_INTERVAL = 30           # log one aggregated summary every N frames, never per-frame

# One shared FrameValidators instance - the underlying MediaPipe models
# are expensive to construct, so every session reuses the same detectors.
_validators = FrameValidators()


@dataclass
class RealtimeFrameResult:
    frame_status: str                  # "ok" | "no_person" | "multiple_people" | "partial_body" | "no_hand" | "partial_hand"
    raw_gesture: str | None
    raw_confidence: float | None
    stable_gesture: str | None         # only set once stability criteria are met
    stable_confidence: float | None
    stability_progress: int            # how many consecutive matching frames so far
    stability_required: int
    unstable_frame_count: int          # total frames this session where the prediction changed
    inference_latency_ms: float
    fps: float
    feedback: list[str] = field(default_factory=list)
    landmarks: list[float] | None = None  # 63 floats (21 hand points x,y,z, normalized 0-1) - only set on an "ok" frame with a detected hand. Frontend-only (skeleton overlay); not used by any scoring/assessment logic.

    def to_dict(self) -> dict:
        return {
            "frame_status": self.frame_status,
            "raw_gesture": self.raw_gesture,
            "raw_confidence": self.raw_confidence,
            "stable_gesture": self.stable_gesture,
            "stable_confidence": self.stable_confidence,
            "stability_progress": self.stability_progress,
            "stability_required": self.stability_required,
            "unstable_frame_count": self.unstable_frame_count,
            "inference_latency_ms": self.inference_latency_ms,
            "fps": self.fps,
            "feedback": self.feedback,
            "landmarks": self.landmarks,
        }


class RealtimeGestureSession:
    def __init__(self, buffer_size=DEFAULT_BUFFER_SIZE, stability_frames=DEFAULT_STABILITY_FRAMES,
                 confidence_threshold=DEFAULT_CONFIDENCE_THRESHOLD):
        self.landmark_buffer = deque(maxlen=buffer_size)   # Temporal Buffer (for a future sequence model)
        self.prediction_window = deque(maxlen=stability_frames)
        self.stability_frames_required = stability_frames
        self.confidence_threshold = confidence_threshold

        self.unstable_frame_count = 0
        self.last_stable_gesture = None
        self._last_frame_time = None
        self._frame_times = deque(maxlen=10)  # for a smoothed FPS estimate

        # Phase 5.1: person/pose validation frequency. Frame 0 (and every
        # PERSON_VALIDATION_INTERVAL-th frame after) runs the full
        # face+pose+hand check; the frames in between only re-check the
        # hand, trusting the most recent person/pose result. See
        # FrameValidators.validate()'s docstring for the responsiveness
        # trade-off this makes.
        self._frame_index = 0
        self._validation_interval = max(1, settings.PERSON_VALIDATION_INTERVAL)

        # Phase 4: aggregate performance stats. Bounded so memory never
        # grows unbounded in a long-running session; logged as one summary
        # line every STATS_LOG_INTERVAL frames instead of per-frame.
        self._latency_samples_ms = deque(maxlen=200)
        self._frames_processed = 0

    def process_frame(self, frame) -> RealtimeFrameResult:
        start = time.perf_counter()
        now = time.time()
        fps = 0.0
        if self._last_frame_time is not None:
            self._frame_times.append(now - self._last_frame_time)
            if self._frame_times:
                avg_dt = sum(self._frame_times) / len(self._frame_times)
                fps = round(1 / avg_dt, 1) if avg_dt > 0 else 0.0
        self._last_frame_time = now

        check_person_pose = (self._frame_index % self._validation_interval == 0)
        self._frame_index += 1
        validation = _validators.validate(frame, check_person_pose=check_person_pose)
        status = validation["status"]

        if status != "ok":
            self.prediction_window.clear()  # any invalid frame breaks the current stability streak
            if status == "no_hand" and not check_person_pose:
                # A skipped-validation frame lost the hand - force a full
                # person/pose re-check next frame instead of waiting out
                # the rest of the interval, so "person left frame" is
                # never masked for more than one extra frame.
                self._frame_index = 0
            latency_ms = round((time.perf_counter() - start) * 1000, 3)
            self._record_latency(latency_ms)
            return RealtimeFrameResult(
                frame_status=status, raw_gesture=None, raw_confidence=None,
                stable_gesture=None, stable_confidence=None,
                stability_progress=0, stability_required=self.stability_frames_required,
                unstable_frame_count=self.unstable_frame_count,
                inference_latency_ms=latency_ms, fps=fps,
                feedback=self._feedback_for_invalid_frame(status),
            )

        raw_landmarks = validation["raw_landmarks"]
        features = normalize_row(raw_landmarks)
        self.landmark_buffer.append(features)  # Temporal Buffer grows here

        model, model_version = load_latest_model()
        if model is None:
            latency_ms = round((time.perf_counter() - start) * 1000, 3)
            self._record_latency(latency_ms)
            return RealtimeFrameResult(
                frame_status="ok", raw_gesture=None, raw_confidence=None,
                stable_gesture=None, stable_confidence=None,
                stability_progress=0, stability_required=self.stability_frames_required,
                unstable_frame_count=self.unstable_frame_count,
                inference_latency_ms=latency_ms, fps=fps,
                feedback=["No trained model is available yet."],
                landmarks=raw_landmarks,
            )

        probabilities = model.predict_proba([features])[0]
        best_index = probabilities.argmax()
        raw_gesture = str(model.classes_[best_index])
        raw_confidence = round(float(probabilities[best_index]), 4)

        # --- Stable Gesture Detection ---
        if self.prediction_window and self.prediction_window[-1][0] != raw_gesture:
            self.unstable_frame_count += 1
        self.prediction_window.append((raw_gesture, raw_confidence))

        stable_gesture, stable_confidence = self._check_stability()

        feedback = self._feedback_for_valid_frame(validation, raw_confidence, stable_gesture)

        latency_ms = round((time.perf_counter() - start) * 1000, 3)
        self._record_latency(latency_ms)
        return RealtimeFrameResult(
            frame_status="ok", raw_gesture=raw_gesture, raw_confidence=raw_confidence,
            stable_gesture=stable_gesture, stable_confidence=stable_confidence,
            stability_progress=len(self.prediction_window), stability_required=self.stability_frames_required,
            unstable_frame_count=self.unstable_frame_count,
            inference_latency_ms=latency_ms, fps=fps,
            feedback=feedback,
            landmarks=raw_landmarks,
        )

    def _record_latency(self, latency_ms: float) -> None:
        """
        Phase 4: bounded, structured performance tracking. Appends this
        frame's latency, then every STATS_LOG_INTERVAL frames logs one
        aggregated INFO line (mean/median/p95/fps) - never one log line
        per frame.
        """
        self._latency_samples_ms.append(latency_ms)
        self._frames_processed += 1
        if self._frames_processed % STATS_LOG_INTERVAL == 0:
            samples = list(self._latency_samples_ms)
            samples.sort()
            mean_ms = round(statistics.mean(samples), 2)
            median_ms = round(statistics.median(samples), 2)
            p95_ms = round(samples[int(len(samples) * 0.95) - 1], 2)
            avg_dt = sum(self._frame_times) / len(self._frame_times) if self._frame_times else 0
            actual_fps = round(1 / avg_dt, 2) if avg_dt > 0 else 0.0
            logger.info(
                "Real-time pipeline stats (last %d frames): mean=%sms median=%sms p95=%sms fps=%s",
                len(samples), mean_ms, median_ms, p95_ms, actual_fps,
            )

    def _check_stability(self) -> tuple[str | None, float | None]:
        if len(self.prediction_window) < self.stability_frames_required:
            return None, None
        gestures = [g for g, _ in self.prediction_window]
        if len(set(gestures)) != 1:
            return None, None
        confidences = [c for _, c in self.prediction_window]
        avg_confidence = round(sum(confidences) / len(confidences), 4)
        if avg_confidence < self.confidence_threshold:
            return None, None
        self.last_stable_gesture = gestures[0]
        return gestures[0], avg_confidence

    @staticmethod
    def _feedback_for_invalid_frame(status: str) -> list[str]:
        messages = {
            "no_person": "Please make sure you are visible in the camera frame.",
            "multiple_people": "Only one person should be present in the camera view.",
            "partial_body": "Please keep your upper body fully visible inside the camera frame.",
            "no_hand": "No hand detected - show your hand to the camera.",
            "partial_hand": "Your hand is partially out of frame - move it fully into view.",
        }
        return [messages[status]] if status in messages else []

    def _feedback_for_valid_frame(self, validation: dict, raw_confidence: float, stable_gesture: str | None) -> list[str]:
        feedback = []
        hand_center = validation.get("hand_center")
        if hand_center:
            x, y = hand_center
            if abs(x - 0.5) > CENTER_MARGIN or abs(y - 0.5) > CENTER_MARGIN:
                feedback.append("Move your hand closer to the center of the frame.")

        if stable_gesture is None and len(self.prediction_window) >= 2:
            # A prediction kept forming but never reached the required streak -
            # the classic "moved before it stabilized" case.
            recent_gestures = [g for g, _ in self.prediction_window]
            if len(set(recent_gestures)) > 1:
                feedback.append("Your hand moved before the prediction stabilized. Try holding it steadier.")

        if stable_gesture is None and raw_confidence is not None and raw_confidence < self.confidence_threshold:
            feedback.append("Hold the gesture slightly longer before releasing.")

        return feedback

    def get_stability_score(self) -> float:
        """0-1: how consistent the CURRENT prediction window is right now
        - not a lifetime average over the whole session.

        Deliberately does NOT use unstable_frame_count/total-frames here
        (an earlier version did): that ratio keeps accumulating for the
        life of the session, so a learner who took a few seconds to move
        their hand into position (naturally flickering through a few raw
        predictions along the way) would have their score permanently
        dragged down even after holding the correct sign perfectly still
        for the full stability window - exactly the "overlay says 5/5
        stable, submit still says UNSTABLE" mismatch this replaces.
        unstable_frame_count itself is untouched and still exposed via
        RealtimeFrameResult for the session-wide informational display.
        """
        if not self.prediction_window:
            return 0.0
        gestures = [g for g, _ in self.prediction_window]
        most_common_count = max(gestures.count(g) for g in set(gestures))
        return round(most_common_count / len(gestures), 4)


# ---- Per-session registry (in-memory, ephemeral) ----
_sessions: dict[str, RealtimeGestureSession] = {}


def create_session(session_id: str):
    _sessions[session_id] = RealtimeGestureSession()


def get_session(session_id: str) -> RealtimeGestureSession | None:
    return _sessions.get(session_id)


def remove_session(session_id: str):
    _sessions.pop(session_id, None)