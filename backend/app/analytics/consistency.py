"""
consistency.py
-----------------
Sprint 6 / Phase 9: is the learner practicing consistently.

A "meaningful practice day" = a calendar day (UTC) with at least
`MIN_MEANINGFUL_ATTEMPTS_PER_ACTIVE_DAY` meaningful AssessmentRecord
rows - real assessed attempts, not raw webcam frames (Phase 9's
explicit warning; the live-frame endpoint never creates
AssessmentRecord rows at all, so this filter is automatic by
construction, not an extra check bolted on).

Formula (documented, weights centralized in constants.py):

  consistency_score =
      60% x (active_days_in_window / window_days), capped at 100%
    + 25% x min(current_streak_days, STREAK_CAP_DAYS) / STREAK_CAP_DAYS
    + 15% x regularity_score

  regularity_score = 1.0 if longest_gap_days <= MAX_GAP_FOR_FULL_CREDIT,
  else linearly reduced to 0 as the gap grows to the full window size.

All on a 0-100 scale.
"""

from datetime import datetime, timedelta, timezone

from app.analytics import constants as C
from app.analytics.sign_metrics import meaningful_attempts


def _active_days(attempts: list, *, window_days: int, now: datetime) -> set:
    cutoff = now - timedelta(days=window_days)
    counts: dict = {}
    for a in attempts:
        if a.created_at < cutoff:
            continue
        day = a.created_at.date()
        counts[day] = counts.get(day, 0) + 1
    return {day for day, count in counts.items() if count >= C.MIN_MEANINGFUL_ATTEMPTS_PER_ACTIVE_DAY}


def _current_streak(active_days: set, *, now: datetime) -> int:
    streak = 0
    day = now.date()
    while day in active_days:
        streak += 1
        day -= timedelta(days=1)
    return streak


def _longest_gap_days(active_days: set, *, window_days: int, now: datetime) -> int:
    if not active_days:
        return window_days
    sorted_days = sorted(active_days)
    gaps = [(sorted_days[i] - sorted_days[i - 1]).days for i in range(1, len(sorted_days))]
    # Also count the gap from the window start to the first active day,
    # and from the last active day to today - a learner who was active
    # only once, long ago, shouldn't look "regular."
    window_start = (now - timedelta(days=window_days)).date()
    gaps.append((sorted_days[0] - window_start).days)
    gaps.append((now.date() - sorted_days[-1]).days)
    return max(gaps) if gaps else 0


def compute_consistency(attempts: list, *, window_days: int = C.CONSISTENCY_WINDOW_DAYS, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    relevant = meaningful_attempts(attempts)

    active_days = _active_days(relevant, window_days=window_days, now=now)
    active_day_count = len(active_days)
    streak = _current_streak(active_days, now=now)
    longest_gap = _longest_gap_days(active_days, window_days=window_days, now=now)

    active_days_component = min(active_day_count / window_days, 1.0) * 100
    streak_component = min(streak / C.CONSISTENCY_STREAK_CAP_DAYS, 1.0) * 100

    if longest_gap <= C.CONSISTENCY_MAX_GAP_FOR_FULL_CREDIT:
        regularity_component = 100.0
    else:
        span = max(window_days - C.CONSISTENCY_MAX_GAP_FOR_FULL_CREDIT, 1)
        regularity_component = max(0.0, 100.0 * (1 - (longest_gap - C.CONSISTENCY_MAX_GAP_FOR_FULL_CREDIT) / span))

    score = round(
        C.CONSISTENCY_ACTIVE_DAYS_WEIGHT * active_days_component
        + C.CONSISTENCY_STREAK_WEIGHT * streak_component
        + C.CONSISTENCY_REGULARITY_WEIGHT * regularity_component,
        2,
    )
    score = min(max(score, 0.0), 100.0)

    return {
        "score": score,
        "active_days_in_window": active_day_count,
        "window_days": window_days,
        "current_streak_days": streak,
        "longest_inactivity_gap_days": longest_gap,
    }
