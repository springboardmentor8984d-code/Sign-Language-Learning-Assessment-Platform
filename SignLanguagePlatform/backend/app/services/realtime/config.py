"""
Configuration constants for the real-time gesture pipeline.

Everything that used to be a "magic number" scattered through the
temporal buffer / stable-gesture-detector / scoring code lives here so it
can be tuned (or overridden by an environment variable) in one place, and
so the frontend can fetch the *same* numbers from
``GET /api/v1/realtime/config`` instead of hardcoding a second copy that
could drift out of sync with the backend.

Nothing here changes the existing hand-only ASL model's input contract --
these constants only control the *infrastructure* around it (buffering,
stability, validation, scoring).
"""

from __future__ import annotations

import os

# --------------------------------------------------------------------- #
# Temporal buffer
# --------------------------------------------------------------------- #
# How many recent hand-landmark vectors (21 landmarks x [x, y, z] = 63
# numbers each) are kept in the sliding FIFO window. Sized per the mentor
# spec ("approximately 20-30 vectors"). Exposed for a future sequence
# model (LSTM/Transformer) -- NOT used by the current Random Forest model,
# which still only ever sees a single frame's 26 engineered features.
TEMPORAL_BUFFER_SIZE: int = int(os.getenv("TEMPORAL_BUFFER_SIZE", "30"))

# --------------------------------------------------------------------- #
# Stable gesture detection
# --------------------------------------------------------------------- #
# Number of consecutive frames the same predicted label must appear in
# before it is "accepted" as a stable gesture.
STABLE_FRAME_THRESHOLD: int = int(os.getenv("STABLE_FRAME_THRESHOLD", "5"))

# After a gesture is ACCEPTED, require this many consecutive
# invalid/changed/low-confidence frames before allowing the state machine
# to leave COOLDOWN and start collecting the next gesture. Prevents one
# held handshape from being scored as dozens of separate attempts.
COOLDOWN_RELEASE_FRAMES: int = int(os.getenv("COOLDOWN_RELEASE_FRAMES", "3"))

# Minimum model confidence for a per-frame prediction to even be counted
# towards stability agreement (frames below this are treated as "unstable").
MIN_STABLE_FRAME_CONFIDENCE: float = float(os.getenv("MIN_STABLE_FRAME_CONFIDENCE", "0.55"))

# --------------------------------------------------------------------- #
# Gesture stability score (0-100)
# --------------------------------------------------------------------- #
# Average per-landmark movement (in normalized image-coordinate units,
# roughly 0-1 per axis) between consecutive valid frames that is
# considered "perfectly still" -> maps to a stability score of 100.
STABILITY_MOVEMENT_FLOOR: float = float(os.getenv("STABILITY_MOVEMENT_FLOOR", "0.002"))

# Average per-landmark movement at/above which the stability score bottoms
# out at 0. Chosen generously above natural micro-jitter so small,
# involuntary hand tremor doesn't tank the score.
STABILITY_MOVEMENT_CEILING: float = float(os.getenv("STABILITY_MOVEMENT_CEILING", "0.05"))

# --------------------------------------------------------------------- #
# Per-attempt "Overall Assessment Score" weights (NOT the SRS's separate
# higher-level "Learning Performance Score", which is a different,
# session/course-level metric owned by the analytics layer).
#
#   overall_assessment_score =
#       HAND_SHAPE_WEIGHT   * hand_shape_score        (0-100)
#     + CONFIDENCE_WEIGHT   * stable_confidence * 100
#     + TIMING_WEIGHT       * timing_score            (0-100)
#     + STABILITY_WEIGHT    * gesture_stability_score  (0-100)
#
# Weights are configurable here and must sum to 1.0.
# --------------------------------------------------------------------- #
HAND_SHAPE_WEIGHT: float = float(os.getenv("ASSESSMENT_HAND_SHAPE_WEIGHT", "0.45"))
CONFIDENCE_WEIGHT: float = float(os.getenv("ASSESSMENT_CONFIDENCE_WEIGHT", "0.30"))
TIMING_WEIGHT: float = float(os.getenv("ASSESSMENT_TIMING_WEIGHT", "0.10"))
STABILITY_WEIGHT: float = float(os.getenv("ASSESSMENT_STABILITY_WEIGHT", "0.15"))

_weight_sum = HAND_SHAPE_WEIGHT + CONFIDENCE_WEIGHT + TIMING_WEIGHT + STABILITY_WEIGHT
if abs(_weight_sum - 1.0) > 1e-6:
    raise ValueError(
        "Overall assessment score weights must sum to 1.0, got "
        f"{_weight_sum} (hand_shape={HAND_SHAPE_WEIGHT}, confidence={CONFIDENCE_WEIGHT}, "
        f"timing={TIMING_WEIGHT}, stability={STABILITY_WEIGHT})."
    )

# Gesture completion time (seconds) considered "ideal" (full timing score)
# vs. the time at/above which the timing component bottoms out at 0.
TIMING_IDEAL_SECONDS: float = float(os.getenv("TIMING_IDEAL_SECONDS", "1.5"))
TIMING_MAX_SECONDS: float = float(os.getenv("TIMING_MAX_SECONDS", "6.0"))

# --------------------------------------------------------------------- #
# Frame validation
# --------------------------------------------------------------------- #
# Minimum fraction of the 21 hand landmarks that must have finite,
# in-frame (0-1) x/y coordinates for the hand to be considered "complete".
MIN_HAND_LANDMARK_VISIBILITY: float = float(os.getenv("MIN_HAND_LANDMARK_VISIBILITY", "1.0"))

# A hand is considered "centered enough" if its landmark centroid falls
# within this normalized margin from the frame edges (0 = edges, 0.5 = exact center-only).
HAND_CENTER_MARGIN: float = float(os.getenv("HAND_CENTER_MARGIN", "0.08"))
