"""
Gesture stability scoring.

Formula (documented per mentor requirement #15):

    For each pair of consecutive VALID frames in the accepted gesture's
    landmark window:

        movement_t = mean_over_21_landmarks( euclidean_distance(landmark_t, landmark_t-1) )

    avg_movement = mean(movement_t for all consecutive pairs)

    stability_score (0-100) = clamp(
        100 * (1 - (avg_movement - FLOOR) / (CEILING - FLOOR)),
        0, 100
    )

  - FLOOR (STABILITY_MOVEMENT_FLOOR): average movement at/below which the
    hand is considered perfectly still -> score 100.
  - CEILING (STABILITY_MOVEMENT_CEILING): average movement at/above which
    the hand is considered too shaky to trust -> score 0.
  - Movement is computed on normalized (x, y, z) landmark coordinates
    (the same space MediaPipe returns), so the score is naturally
    resolution/camera-independent.
  - Division-by-zero is avoided: fewer than 2 valid frames -> score
    defaults to a neutral 100 (nothing to compare, so we don't penalize).
"""

from __future__ import annotations

import math
from typing import List, Sequence

from app.services.realtime.config import STABILITY_MOVEMENT_CEILING, STABILITY_MOVEMENT_FLOOR

LandmarkVector = Sequence[float]  # flat 63-length vector (21 landmarks x xyz)


def _frame_distance(a: LandmarkVector, b: LandmarkVector) -> float:
    """Mean per-landmark Euclidean distance between two flat 63-vectors."""
    if len(a) != len(b) or len(a) == 0:
        return 0.0
    num_landmarks = len(a) // 3
    total = 0.0
    counted = 0
    for i in range(num_landmarks):
        ax, ay, az = a[i * 3], a[i * 3 + 1], a[i * 3 + 2]
        bx, by, bz = b[i * 3], b[i * 3 + 1], b[i * 3 + 2]
        if not all(math.isfinite(v) for v in (ax, ay, az, bx, by, bz)):
            continue
        total += math.sqrt((ax - bx) ** 2 + (ay - by) ** 2 + (az - bz) ** 2)
        counted += 1
    return (total / counted) if counted else 0.0


def compute_gesture_stability_score(
    landmark_sequence: Sequence[LandmarkVector],
    floor: float = STABILITY_MOVEMENT_FLOOR,
    ceiling: float = STABILITY_MOVEMENT_CEILING,
) -> float:
    """Compute a 0-100 stability score from a sequence of flat landmark
    vectors (oldest -> newest), ignoring frames with non-finite values."""
    valid_frames: List[LandmarkVector] = [
        f for f in landmark_sequence if f and all(math.isfinite(v) for v in f)
    ]

    if len(valid_frames) < 2:
        # Not enough data to measure movement -- don't penalize.
        return 100.0

    movements = [
        _frame_distance(valid_frames[i - 1], valid_frames[i]) for i in range(1, len(valid_frames))
    ]
    avg_movement = sum(movements) / len(movements)

    span = ceiling - floor
    if span <= 0:
        return 100.0

    normalized = (avg_movement - floor) / span
    score = 100.0 * (1.0 - normalized)
    return max(0.0, min(100.0, score))
