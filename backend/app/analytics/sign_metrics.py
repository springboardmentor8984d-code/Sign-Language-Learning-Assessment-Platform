"""
sign_metrics.py
------------------
Sprint 6 / Phases 3-4: per-sign performance metrics and explicit state
classification.

Pure functions of an attempts list - no database access here (that's
the repository/service's job) - so these are cheap to unit test with
plain fake attempt objects. Every function accepts anything with the
same attribute shape as `AssessmentRecord` (duck-typed), which is what
both real ORM rows and lightweight test fakes provide.
"""

from collections import defaultdict
from datetime import datetime

from app.analytics import constants as C


def _is_meaningful(attempt) -> bool:
    """Phase 3/6: only a genuine, stable, confident classification
    attempt counts as a 'meaningful' data point for accuracy purposes.
    Falls back to True for legacy rows with no assessment_state at all
    (pre-Sprint-5 data) - those still have valid is_correct data,
    just not the newer state machine's benefit of the doubt."""
    state = getattr(attempt, "assessment_state", None)
    if state is None:
        return True
    return state in C.MEANINGFUL_ASSESSMENT_STATES


def meaningful_attempts(attempts: list) -> list:
    return [a for a in attempts if _is_meaningful(a)]


def classify_sign_state(*, attempts_for_sign: int, recent_accuracy: float | None) -> str:
    """
    Phase 4: the ONLY place that turns (attempt count, recent accuracy)
    into a state - never inlined elsewhere, so the thresholds
    (constants.py) are the single source of truth.
    """
    if attempts_for_sign == 0:
        return "UNATTEMPTED"
    if attempts_for_sign < C.MIN_ATTEMPTS_FOR_RELIABLE_STATE:
        return "INSUFFICIENT_DATA"

    # recent_accuracy is guaranteed non-None once we're past the
    # UNATTEMPTED/INSUFFICIENT_DATA checks (there's at least one
    # meaningful attempt to compute it from).
    if recent_accuracy < C.WEAK_ACCURACY_MAX:
        return "WEAK"
    if recent_accuracy < C.DEVELOPING_ACCURACY_MAX:
        return "DEVELOPING"
    if recent_accuracy < C.STRONG_ACCURACY_MAX:
        return "STRONG"
    # MASTERED needs both a high recent accuracy AND a higher minimum
    # sample count (Phase 21: never from one lucky attempt).
    if attempts_for_sign >= C.MASTERED_MIN_ATTEMPTS:
        return "MASTERED"
    return "STRONG"


def compute_sign_metrics(attempts_for_sign: list, *, recent_window: int = C.RECENT_WINDOW_SMALL) -> dict:
    """
    All metrics for ONE sign, given every attempt this learner has made
    on it (any order). `attempts_for_sign` may be empty - the
    UNATTEMPTED case is handled explicitly and cheaply, never inferred
    from a division that happens to work out to a misleading number.
    """
    total_attempts = len(attempts_for_sign)
    if total_attempts == 0:
        return {
            "attempts": 0, "correct_attempts": 0, "incorrect_attempts": 0,
            "accuracy_rate": None, "average_gesture_quality": None,
            "average_classification_confidence": None, "average_stability": None,
            "average_attempt_score": None, "best_score": None, "recent_score": None,
            "last_practiced_at": None, "state": "UNATTEMPTED",
            f"recent_{recent_window}_accuracy": None,
        }

    chronological = sorted(attempts_for_sign, key=lambda a: a.created_at)
    meaningful = meaningful_attempts(chronological)

    correct = sum(1 for a in meaningful if a.is_correct)
    incorrect = len(meaningful) - correct
    accuracy_rate = round(correct / len(meaningful), 4) if meaningful else None

    qualities = [a.gesture_quality_score for a in meaningful if a.gesture_quality_score is not None]
    avg_quality = round(sum(qualities) / len(qualities), 2) if qualities else None

    confidences = [a.confidence for a in meaningful if a.confidence is not None]
    avg_confidence = round(sum(confidences) / len(confidences), 4) if confidences else None

    # stability_score on AssessmentRecord is 0-1 (see assessment_service.py) - report on that native scale.
    stabilities = [a.stability_score for a in chronological if a.stability_score is not None]
    avg_stability = round(sum(stabilities) / len(stabilities), 4) if stabilities else None

    scores = [a.overall_score for a in meaningful if a.overall_score is not None]
    avg_score = round(sum(scores) / len(scores), 4) if scores else None
    best_score = round(max(scores), 4) if scores else None

    recent_meaningful = meaningful[-recent_window:]
    recent_accuracy = None
    recent_score = None
    if recent_meaningful:
        recent_correct = sum(1 for a in recent_meaningful if a.is_correct)
        recent_accuracy = round(recent_correct / len(recent_meaningful), 4)
        recent_scores = [a.overall_score for a in recent_meaningful if a.overall_score is not None]
        recent_score = round(sum(recent_scores) / len(recent_scores), 4) if recent_scores else None

    last_practiced_at = chronological[-1].created_at

    # State uses the SAME recent-window accuracy computed above (Phase 4:
    # centralized, single source of truth - not recomputed differently here).
    effective_recent_accuracy = recent_accuracy if recent_accuracy is not None else accuracy_rate
    state = classify_sign_state(
        attempts_for_sign=len(meaningful) if meaningful else 0,
        recent_accuracy=effective_recent_accuracy,
    )

    return {
        "attempts": total_attempts,
        "correct_attempts": correct,
        "incorrect_attempts": incorrect,
        "accuracy_rate": accuracy_rate,
        "average_gesture_quality": avg_quality,
        "average_classification_confidence": avg_confidence,
        "average_stability": avg_stability,
        "average_attempt_score": avg_score,
        "best_score": best_score,
        "recent_score": recent_score,
        "last_practiced_at": last_practiced_at.isoformat() if isinstance(last_practiced_at, datetime) else last_practiced_at,
        "state": state,
        f"recent_{recent_window}_accuracy": recent_accuracy,
    }


def compute_all_sign_metrics(attempts: list, all_signs: set[str], *, recent_window: int = C.RECENT_WINDOW_SMALL) -> dict[str, dict]:
    """
    Phase 3/4: metrics for EVERY sign the platform supports, not just
    ones with attempts - so `UNATTEMPTED` signs are represented
    explicitly rather than simply absent (which would be easy to
    misread as "the strongest possible sign" by an unwary caller).
    """
    by_sign: dict[str, list] = defaultdict(list)
    for a in attempts:
        by_sign[a.expected_gesture].append(a)

    results = {}
    for sign in all_signs:
        results[sign] = compute_sign_metrics(by_sign.get(sign, []), recent_window=recent_window)
    # Also include any attempted sign not in all_signs (e.g. content
    # changed after attempts were recorded) - better to surface than to
    # silently drop real historical data.
    for sign in by_sign:
        if sign not in results:
            results[sign] = compute_sign_metrics(by_sign[sign], recent_window=recent_window)
    return results


def strongest_and_weakest(sign_metrics: dict[str, dict], *, limit: int = 5) -> tuple[list[dict], list[dict]]:
    """
    Phase 4's core guarantee: UNATTEMPTED and INSUFFICIENT_DATA signs
    NEVER appear in either list - a 0-attempt sign cannot become the
    "weakest" sign just because it has no accuracy to disqualify it.
    """
    ranked = [
        {"sign": sign, **m} for sign, m in sign_metrics.items()
        if m["state"] not in ("UNATTEMPTED", "INSUFFICIENT_DATA")
    ]
    ranked.sort(key=lambda m: m[f"recent_{C.RECENT_WINDOW_SMALL}_accuracy"] if m.get(f"recent_{C.RECENT_WINDOW_SMALL}_accuracy") is not None else m["accuracy_rate"])
    weakest = ranked[:limit]
    strongest = list(reversed(ranked))[:limit]
    return strongest, weakest
