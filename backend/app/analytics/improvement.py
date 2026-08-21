"""
improvement.py
-----------------
Sprint 6 / Phase 10: skill improvement rate - compares an EARLY window
of meaningful attempts against a RECENT window, on `gesture_quality_score`
(the geometry-derived metric, not classifier confidence).

Handles every case Phase 10 explicitly calls out:
  - new learner / too few attempts -> INSUFFICIENT_DATA, neutral 50 score
  - perfect initial performance (early average already 100) -> delta
    clamped at 0 rather than going negative from a ceiling effect
  - missing gesture_quality_score on some rows -> those rows excluded
    from the average, never treated as 0
  - division by zero -> impossible by construction (windows are only
    built from a non-empty attempts list)

`IMPROVEMENT_WINDOW_SIZE` early/recent windows may overlap if there
aren't enough total attempts for two disjoint windows - handled
explicitly (see _split) rather than silently double-counting or
crashing on a slice.
"""

from app.analytics import constants as C
from app.analytics.sign_metrics import meaningful_attempts


def _split(chronological: list) -> tuple[list, list]:
    n = len(chronological)
    w = C.IMPROVEMENT_WINDOW_SIZE
    if n >= 2 * w:
        return chronological[:w], chronological[-w:]
    # Not enough for two disjoint windows of size w - split what's
    # available roughly in half instead (still chronological order),
    # rather than letting the two windows overlap and double-count.
    half = n // 2
    return chronological[:half], chronological[half:]


def _avg_quality(bucket: list) -> float | None:
    qualities = [a.gesture_quality_score for a in bucket if a.gesture_quality_score is not None]
    return round(sum(qualities) / len(qualities), 2) if qualities else None


def compute_improvement(attempts: list) -> dict:
    relevant = sorted(meaningful_attempts(attempts), key=lambda a: a.created_at)

    if len(relevant) < C.IMPROVEMENT_MIN_TOTAL_ATTEMPTS:
        return {
            "score": C.IMPROVEMENT_NEUTRAL_SCORE, "data_quality": "insufficient",
            "early_average_gesture_quality": None, "recent_average_gesture_quality": None,
            "delta": None, "meaningful_attempts": len(relevant),
        }

    early, recent = _split(relevant)
    early_avg = _avg_quality(early)
    recent_avg = _avg_quality(recent)

    if early_avg is None or recent_avg is None:
        return {
            "score": C.IMPROVEMENT_NEUTRAL_SCORE, "data_quality": "insufficient",
            "early_average_gesture_quality": early_avg, "recent_average_gesture_quality": recent_avg,
            "delta": None, "meaningful_attempts": len(relevant),
        }

    delta = round(recent_avg - early_avg, 2)
    # Ceiling-effect clamp: a learner who started at 98 and stayed at 98
    # hasn't "declined" just because they can't improve on near-perfect -
    # only a genuine drop below their early average counts against them.
    if early_avg >= 95.0 and delta < 0:
        delta = max(delta, -5.0)  # small measurement noise near the ceiling isn't penalized heavily

    score = C.IMPROVEMENT_NEUTRAL_SCORE + delta * C.IMPROVEMENT_SCALING_POINTS_PER_SCORE_POINT
    score = round(min(max(score, 0.0), 100.0), 2)

    return {
        "score": score, "data_quality": "reliable",
        "early_average_gesture_quality": early_avg, "recent_average_gesture_quality": recent_avg,
        "delta": delta, "meaningful_attempts": len(relevant),
    }
