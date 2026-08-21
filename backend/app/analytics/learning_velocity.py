"""
learning_velocity.py
-----------------------
Sprint 6 / Phase 8: "how quickly is the learner progressing" -
deliberately NOT a single opaque number. Four interpretable
components, each with an exact, documented definition (also written up
in docs/learning_intelligence.md §Learning Velocity):

  lessons_completed_last_7_days
      Count of lessons whose FIRST engagement (viewed_at if present,
      else the earliest attempt timestamp for that lesson) falls in
      the last 7 days. Uses first-engagement, not last_practiced_at
      (which is overwritten on every attempt and can't tell you WHEN
      a lesson was first completed).

  signs_reaching_proficiency
      Count of signs whose per-sign state (sign_metrics.classify_sign_state,
      evaluated on a trailing RECENT_WINDOW_SMALL-attempt window, walked
      forward attempt-by-attempt) crossed into STRONG or MASTERED for
      the FIRST time within the last 7 days. A sign that was already
      STRONG before this window doesn't count again.

  average_attempts_to_proficiency
      Across every sign that has EVER reached STRONG/MASTERED (not
      just in the last 7 days), the average number of meaningful
      attempts on that sign it took to first cross the threshold.
      None if no sign has reached proficiency yet.

  velocity_trend
      Compares signs_reaching_proficiency in the last 7 days against
      the previous 7-day window (days 8-14 ago): IMPROVING (more this
      week), DECLINING (fewer), STABLE (equal), or INSUFFICIENT_DATA
      (no sign has ever reached proficiency, so there's nothing yet to
      trend).
"""

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from app.analytics import constants as C
from app.analytics.sign_metrics import classify_sign_state, meaningful_attempts


def _first_engagement_at(lesson_progress_row, attempts_for_lesson: list) -> datetime | None:
    candidates = []
    if lesson_progress_row is not None and lesson_progress_row.viewed_at is not None:
        candidates.append(lesson_progress_row.viewed_at)
    if attempts_for_lesson:
        candidates.append(min(a.created_at for a in attempts_for_lesson))
    return min(candidates) if candidates else None


def _lessons_completed_in_window(attempts: list, lesson_progress_rows: list, *, window_days: int, now: datetime) -> int:
    progress_by_lesson = {p.lesson_id: p for p in lesson_progress_rows}
    attempts_by_lesson: dict[int, list] = defaultdict(list)
    for a in attempts:
        attempts_by_lesson[a.lesson_id].append(a)

    lesson_ids = set(progress_by_lesson.keys()) | set(attempts_by_lesson.keys())
    cutoff = now - timedelta(days=window_days)

    count = 0
    for lesson_id in lesson_ids:
        first_at = _first_engagement_at(progress_by_lesson.get(lesson_id), attempts_by_lesson.get(lesson_id, []))
        if first_at is not None and first_at >= cutoff:
            count += 1
    return count


def _proficiency_crossings(attempts: list) -> dict[str, dict]:
    """
    For every sign, walk its meaningful attempts chronologically and
    find the first attempt at which the trailing-window state becomes
    STRONG or MASTERED. Returns {sign: {"crossed_at": datetime, "attempts_to_proficiency": int}}
    - only for signs that have ever crossed.
    """
    by_sign: dict[str, list] = defaultdict(list)
    for a in meaningful_attempts(attempts):
        by_sign[a.expected_gesture].append(a)

    crossings = {}
    for sign, sign_attempts in by_sign.items():
        chronological = sorted(sign_attempts, key=lambda a: a.created_at)
        for i in range(len(chronological)):
            window = chronological[max(0, i + 1 - C.RECENT_WINDOW_SMALL):i + 1]
            if len(window) < C.MIN_ATTEMPTS_FOR_RELIABLE_STATE:
                continue
            recent_accuracy = round(sum(1 for a in window if a.is_correct) / len(window), 4)
            state = classify_sign_state(attempts_for_sign=i + 1, recent_accuracy=recent_accuracy)
            if state in C.VELOCITY_PROFICIENCY_STATES:
                crossings[sign] = {"crossed_at": chronological[i].created_at, "attempts_to_proficiency": i + 1}
                break
    return crossings


def compute_velocity(attempts: list, lesson_progress_rows: list, *, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)

    lessons_completed_last_7_days = _lessons_completed_in_window(
        attempts, lesson_progress_rows, window_days=C.VELOCITY_RECENT_DAYS, now=now
    )

    crossings = _proficiency_crossings(attempts)
    cutoff_7 = now - timedelta(days=C.VELOCITY_RECENT_DAYS)
    cutoff_14 = now - timedelta(days=C.VELOCITY_RECENT_DAYS * 2)

    signs_reaching_proficiency_last_7_days = sum(1 for c in crossings.values() if c["crossed_at"] >= cutoff_7)
    signs_reaching_proficiency_prior_7_days = sum(
        1 for c in crossings.values() if cutoff_14 <= c["crossed_at"] < cutoff_7
    )

    if crossings:
        average_attempts_to_proficiency = round(
            sum(c["attempts_to_proficiency"] for c in crossings.values()) / len(crossings), 2
        )
    else:
        average_attempts_to_proficiency = None

    if not crossings:
        velocity_trend = "INSUFFICIENT_DATA"
    elif signs_reaching_proficiency_last_7_days > signs_reaching_proficiency_prior_7_days:
        velocity_trend = "IMPROVING"
    elif signs_reaching_proficiency_last_7_days < signs_reaching_proficiency_prior_7_days:
        velocity_trend = "DECLINING"
    else:
        velocity_trend = "STABLE"

    return {
        "lessons_completed_last_7_days": lessons_completed_last_7_days,
        "signs_reaching_proficiency": signs_reaching_proficiency_last_7_days,
        "average_attempts_to_proficiency": average_attempts_to_proficiency,
        "velocity_trend": velocity_trend,
        "signs_reaching_proficiency_all_time": len(crossings),
    }
