"""
progress_trends.py
----------------------
Sprint 6 / Phase 7: is the learner improving, stable, or declining -
over a configurable window (7d / 30d / all-time).

Method (documented, not hidden): meaningful attempts within the window
are split chronologically into an EARLY half and a RECENT half. Each
half needs at least `TREND_MIN_ATTEMPTS_PER_HALF` meaningful attempts,
or the result is INSUFFICIENT_DATA rather than a guess from noise
(Phase 7's explicit warning: one decreased score must never read as
"declining"). The trend direction compares each half's average
`overall_score` (0-100 scale) - the same holistic per-attempt score
Sprint 5 already computes, not a new metric invented here.
"""

from datetime import datetime, timedelta, timezone

from app.analytics import constants as C
from app.analytics.sign_metrics import meaningful_attempts


def _attempts_in_window(attempts: list, window_days: int | None) -> list:
    if window_days is None:
        return attempts
    cutoff = datetime.now(timezone.utc) - timedelta(days=window_days)
    return [a for a in attempts if a.created_at >= cutoff]


def compute_trend(attempts: list, *, window: str = "30d") -> dict:
    """
    `window` is one of constants.TREND_WINDOWS_DAYS's keys ("7d", "30d", "all").
    Returns:
      {
        "window": "30d", "direction": "IMPROVING"|"STABLE"|"DECLINING"|"INSUFFICIENT_DATA",
        "early_average_score": float|None, "recent_average_score": float|None,
        "delta": float|None, "attempts_in_window": int, "meaningful_attempts_in_window": int,
      }
    """
    window_days = C.TREND_WINDOWS_DAYS.get(window, C.TREND_WINDOWS_DAYS["30d"])
    windowed = _attempts_in_window(attempts, window_days)
    relevant = sorted(meaningful_attempts(windowed), key=lambda a: a.created_at)

    base = {
        "window": window, "attempts_in_window": len(windowed),
        "meaningful_attempts_in_window": len(relevant),
    }

    half = len(relevant) // 2
    early, recent = relevant[:half], relevant[half:]

    if len(early) < C.TREND_MIN_ATTEMPTS_PER_HALF or len(recent) < C.TREND_MIN_ATTEMPTS_PER_HALF:
        return {
            **base, "direction": "INSUFFICIENT_DATA",
            "early_average_score": None, "recent_average_score": None, "delta": None,
        }

    def _avg_score(bucket):
        scores = [a.overall_score * 100 for a in bucket if a.overall_score is not None]
        return round(sum(scores) / len(scores), 2) if scores else None

    early_avg = _avg_score(early)
    recent_avg = _avg_score(recent)

    if early_avg is None or recent_avg is None:
        return {**base, "direction": "INSUFFICIENT_DATA", "early_average_score": early_avg,
                "recent_average_score": recent_avg, "delta": None}

    delta = round(recent_avg - early_avg, 2)
    if delta >= C.TREND_IMPROVING_DELTA:
        direction = "IMPROVING"
    elif delta <= C.TREND_DECLINING_DELTA:
        direction = "DECLINING"
    else:
        direction = "STABLE"

    return {
        **base, "direction": direction,
        "early_average_score": early_avg, "recent_average_score": recent_avg, "delta": delta,
    }
