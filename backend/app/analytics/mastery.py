"""
mastery.py
------------
Sprint 6 / Phase 21-22: SIGN-level mastery states - deliberately
distinct from `LearningPathService.get_mastery()`'s LESSON-level
3-state model (learning/practicing/proficient), which is unchanged and
still powers course-progression UI. See docs/learning_intelligence.md
§Mastery Model for why both exist.

States: NOT_STARTED, LEARNING, PRACTICING, PROFICIENT, MASTERED, NEEDS_REVIEW.

Evidence-based transition rules (Phase 21 - never MASTERED from one
attempt):
  NOT_STARTED   - 0 attempts
  LEARNING      - fewer than MIN_ATTEMPTS_FOR_RELIABLE_STATE meaningful attempts
  PRACTICING    - enough attempts, recent accuracy below STRONG_ACCURACY_MAX
  PROFICIENT    - recent accuracy >= STRONG_ACCURACY_MAX, but attempt count
                  below MASTERED_MIN_ATTEMPTS
  MASTERED      - recent accuracy >= STRONG_ACCURACY_MAX AND
                  attempts >= MASTERED_MIN_ATTEMPTS AND practiced recently
                  (not stale - see NEEDS_REVIEW below)
  NEEDS_REVIEW  - was PROFICIENT/MASTERED, but EITHER recent accuracy has
                  dropped NEEDS_REVIEW_RECENT_ACCURACY_DROP below its
                  best-ever score, OR it hasn't been practiced in
                  NEEDS_REVIEW_STALE_DAYS days - a real regression/staleness
                  signal, not a guess.
"""

from datetime import datetime, timezone

from app.analytics import constants as C
from app.analytics.sign_metrics import classify_sign_state, meaningful_attempts


def compute_sign_mastery(attempts_for_sign: list, *, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    relevant = sorted(meaningful_attempts(attempts_for_sign), key=lambda a: a.created_at)

    if not relevant:
        return {"mastery_state": "NOT_STARTED", "reason": "No attempts yet."}

    recent_window = relevant[-C.RECENT_WINDOW_SMALL:]
    recent_accuracy = round(sum(1 for a in recent_window if a.is_correct) / len(recent_window), 4)
    accuracy_state = classify_sign_state(attempts_for_sign=len(relevant), recent_accuracy=recent_accuracy)

    best_ever_accuracy = 0.0
    # Best-ever recent-accuracy achieved at any point in this sign's history -
    # walked the same way learning_velocity does, so "best ever" and "current"
    # are computed consistently.
    for i in range(C.MIN_ATTEMPTS_FOR_RELIABLE_STATE - 1, len(relevant)):
        window = relevant[max(0, i + 1 - C.RECENT_WINDOW_SMALL):i + 1]
        acc = sum(1 for a in window if a.is_correct) / len(window)
        best_ever_accuracy = max(best_ever_accuracy, acc)

    last_practiced_at = relevant[-1].created_at
    days_since_practice = (now - last_practiced_at).days

    if accuracy_state in ("WEAK", "DEVELOPING"):
        return {
            "mastery_state": "PRACTICING" if len(relevant) >= C.MIN_ATTEMPTS_FOR_RELIABLE_STATE else "LEARNING",
            "reason": f"Recent accuracy is {recent_accuracy:.0%}.",
            "recent_accuracy": recent_accuracy, "days_since_practice": days_since_practice,
        }
    if accuracy_state == "INSUFFICIENT_DATA":
        return {
            "mastery_state": "LEARNING", "reason": "Not enough attempts yet to assess reliably.",
            "recent_accuracy": recent_accuracy, "days_since_practice": days_since_practice,
        }

    # accuracy_state is STRONG or MASTERED from here.
    dropped_from_best = (best_ever_accuracy - recent_accuracy) >= C.NEEDS_REVIEW_RECENT_ACCURACY_DROP
    stale = days_since_practice >= C.NEEDS_REVIEW_STALE_DAYS

    if dropped_from_best:
        return {
            "mastery_state": "NEEDS_REVIEW",
            "reason": f"Recent accuracy ({recent_accuracy:.0%}) has dropped from a best of {best_ever_accuracy:.0%}.",
            "recent_accuracy": recent_accuracy, "days_since_practice": days_since_practice,
        }
    if stale:
        return {
            "mastery_state": "NEEDS_REVIEW",
            "reason": f"Not practiced in {days_since_practice} days.",
            "recent_accuracy": recent_accuracy, "days_since_practice": days_since_practice,
        }

    mastery_state = "MASTERED" if accuracy_state == "MASTERED" else "PROFICIENT"
    return {
        "mastery_state": mastery_state, "reason": f"Recent accuracy is {recent_accuracy:.0%}.",
        "recent_accuracy": recent_accuracy, "days_since_practice": days_since_practice,
    }


def next_review_at(mastery_state: str, last_practiced_at: datetime | None) -> str | None:
    """
    Phase 22: computed on-the-fly, NEVER persisted (no new column/table -
    see docs/learning_intelligence.md §Spaced Review for why). A simple,
    explainable rule: `REVIEW_INTERVAL_DAYS[mastery_state]` days after
    the last practice. Returns None for NOT_STARTED (nothing to
    schedule yet).
    """
    from datetime import timedelta

    if mastery_state == "NOT_STARTED" or last_practiced_at is None:
        return None
    interval = C.REVIEW_INTERVAL_DAYS.get(mastery_state, 7)
    return (last_practiced_at + timedelta(days=interval)).isoformat()
