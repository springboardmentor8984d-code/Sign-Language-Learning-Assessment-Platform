"""
test_analytics_engine.py
---------------------------
Sprint 6 / Phase 34: pure unit tests against the analytics engine
modules (app/analytics/*), using lightweight fake attempt objects
instead of real database rows - every function under test is a pure
function of an attempts list, so this is fast and needs no DB.
"""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.analytics import constants as C
from app.analytics.confusion import compute_confusion_matrix, confusion_count_for_sign
from app.analytics.consistency import compute_consistency
from app.analytics.error_patterns import compute_error_patterns
from app.analytics.improvement import compute_improvement
from app.analytics.learning_velocity import compute_velocity
from app.analytics.mastery import compute_sign_mastery
from app.analytics.performance_score import assessment_performance_component, gesture_accuracy_component
from app.analytics.progress_trends import compute_trend
from app.analytics.sign_metrics import classify_sign_state, compute_all_sign_metrics, compute_sign_metrics, strongest_and_weakest

NOW = datetime(2026, 7, 30, tzinfo=timezone.utc)


def make_attempt(*, sign="A", predicted=None, correct=True, days_ago=0, quality=80.0,
                  confidence=0.9, stability=0.9, overall=0.8, state=None, issues=None, lesson_id=1):
    predicted = predicted if predicted is not None else (sign if correct else "Z")
    return SimpleNamespace(
        created_at=NOW - timedelta(days=days_ago),
        expected_gesture=sign, predicted_gesture=predicted, is_correct=correct,
        confidence=confidence, stability_score=stability, overall_score=overall,
        gesture_quality_score=quality, assessment_state=state or ("CORRECT" if correct else "WRONG_GESTURE"),
        detected_issues=issues or [], lesson_id=lesson_id,
    )


# ---------------------------------------------------------------------
# Phase 3-4: per-sign metrics and states
# ---------------------------------------------------------------------

def test_zero_attempts_is_unattempted_not_weak():
    metrics = compute_sign_metrics([])
    assert metrics["state"] == "UNATTEMPTED"
    assert metrics["attempts"] == 0


def test_one_attempt_is_insufficient_data_not_weak():
    attempts = [make_attempt(correct=False)]
    metrics = compute_sign_metrics(attempts)
    assert metrics["state"] == "INSUFFICIENT_DATA"


def test_unattempted_sign_never_appears_in_weakest():
    all_signs = {"A", "B", "C"}
    attempts = [make_attempt(sign="A", correct=True) for _ in range(5)]
    metrics = compute_all_sign_metrics(attempts, all_signs)
    assert metrics["B"]["state"] == "UNATTEMPTED"
    assert metrics["C"]["state"] == "UNATTEMPTED"

    strongest, weakest = strongest_and_weakest(metrics)
    weak_signs = {m["sign"] for m in weakest}
    assert "B" not in weak_signs and "C" not in weak_signs


def test_per_sign_accuracy_correct():
    attempts = [make_attempt(sign="M", correct=(i % 2 == 0)) for i in range(4)]
    metrics = compute_sign_metrics(attempts)
    assert metrics["attempts"] == 4
    assert metrics["correct_attempts"] == 2
    assert metrics["accuracy_rate"] == 0.5


def test_recent_window_accuracy_differs_from_alltime():
    attempts = [make_attempt(sign="M", correct=False, days_ago=10 - i) for i in range(5)]
    attempts += [make_attempt(sign="M", correct=True, days_ago=4 - i) for i in range(5)]
    metrics = compute_sign_metrics(attempts, recent_window=5)
    assert metrics["accuracy_rate"] == 0.5
    assert metrics["recent_5_accuracy"] == 1.0
    assert metrics["state"] in ("STRONG", "MASTERED")


def test_weak_and_developing_and_strong_thresholds():
    assert classify_sign_state(attempts_for_sign=5, recent_accuracy=0.2) == "WEAK"
    assert classify_sign_state(attempts_for_sign=5, recent_accuracy=0.6) == "DEVELOPING"
    assert classify_sign_state(attempts_for_sign=5, recent_accuracy=0.85) == "STRONG"
    assert classify_sign_state(attempts_for_sign=4, recent_accuracy=0.95) == "STRONG"  # high accuracy but below MASTERED_MIN_ATTEMPTS
    assert classify_sign_state(attempts_for_sign=C.MASTERED_MIN_ATTEMPTS, recent_accuracy=0.95) == "MASTERED"


# ---------------------------------------------------------------------
# Phase 5: error patterns
# ---------------------------------------------------------------------

def test_error_pattern_aggregation_counts_and_signs():
    attempts = [
        make_attempt(sign="A", correct=False, issues=[{"category": "THUMB_POSITION"}]),
        make_attempt(sign="S", correct=False, issues=[{"category": "THUMB_POSITION"}]),
        make_attempt(sign="A", correct=True, issues=[]),
    ]
    patterns = compute_error_patterns(attempts)
    assert len(patterns) == 1
    assert patterns[0]["error_type"] == "THUMB_POSITION"
    assert patterns[0]["count"] == 2
    assert set(patterns[0]["affected_signs"]) == {"A", "S"}


def test_error_patterns_never_invent_categories_not_present():
    attempts = [make_attempt(correct=True, issues=[])]
    assert compute_error_patterns(attempts) == []


def test_error_patterns_exclude_non_meaningful_attempts():
    attempts = [make_attempt(state="NO_HAND", issues=[{"category": "HAND_POSITION"}])]
    assert compute_error_patterns(attempts) == []


# ---------------------------------------------------------------------
# Phase 6: confusion matrix
# ---------------------------------------------------------------------

def test_confusion_matrix_counts_pairs():
    attempts = [make_attempt(sign="M", predicted="N", correct=False) for _ in range(4)]
    attempts += [make_attempt(sign="A", predicted="B", correct=False) for _ in range(2)]
    matrix = compute_confusion_matrix(attempts)
    assert matrix[0] == {"expected": "M", "predicted": "N", "count": 4}
    assert confusion_count_for_sign(matrix, "M") == 4
    assert confusion_count_for_sign(matrix, "N") == 4


def test_confusion_matrix_excludes_unstable_and_correct_attempts():
    attempts = [
        make_attempt(sign="M", predicted="M", correct=True),
        make_attempt(sign="M", predicted="N", correct=False, state="UNSTABLE"),
    ]
    assert compute_confusion_matrix(attempts) == []


# ---------------------------------------------------------------------
# Phase 7: progress trend
# ---------------------------------------------------------------------

def test_trend_insufficient_data_with_too_few_attempts():
    attempts = [make_attempt(overall=0.5, days_ago=1)]
    trend = compute_trend(attempts, window="30d")
    assert trend["direction"] == "INSUFFICIENT_DATA"


def test_trend_one_bad_score_does_not_mean_declining():
    attempts = [make_attempt(overall=0.85, days_ago=10 - i) for i in range(5)]
    attempts.append(make_attempt(overall=0.80, days_ago=0))
    trend = compute_trend(attempts, window="30d")
    assert trend["direction"] != "DECLINING"


def test_trend_improving():
    attempts = [make_attempt(overall=0.5, days_ago=20 - i) for i in range(4)]
    attempts += [make_attempt(overall=0.9, days_ago=4 - i) for i in range(4)]
    trend = compute_trend(attempts, window="30d")
    assert trend["direction"] == "IMPROVING"


def test_trend_declining():
    attempts = [make_attempt(overall=0.9, days_ago=20 - i) for i in range(4)]
    attempts += [make_attempt(overall=0.5, days_ago=4 - i) for i in range(4)]
    trend = compute_trend(attempts, window="30d")
    assert trend["direction"] == "DECLINING"


# ---------------------------------------------------------------------
# Phase 8: learning velocity
# ---------------------------------------------------------------------

def test_velocity_insufficient_data_for_new_learner():
    result = compute_velocity([], [], now=NOW)
    assert result["velocity_trend"] == "INSUFFICIENT_DATA"
    assert result["average_attempts_to_proficiency"] is None


def test_velocity_detects_signs_reaching_proficiency():
    attempts = [make_attempt(sign="A", correct=True, days_ago=3 - i) for i in range(4)]
    result = compute_velocity(attempts, [], now=NOW)
    assert result["signs_reaching_proficiency_all_time"] >= 1


# ---------------------------------------------------------------------
# Phase 9: practice consistency
# ---------------------------------------------------------------------

def test_consistency_zero_for_no_attempts():
    result = compute_consistency([], now=NOW)
    assert result["score"] == 0.0
    assert result["active_days_in_window"] == 0


def test_consistency_higher_for_daily_practice_than_sporadic():
    daily = [make_attempt(days_ago=i) for i in range(10)]
    sporadic = [make_attempt(days_ago=0), make_attempt(days_ago=13)]
    daily_score = compute_consistency(daily, now=NOW)["score"]
    sporadic_score = compute_consistency(sporadic, now=NOW)["score"]
    assert daily_score > sporadic_score


def test_consistency_does_not_reward_raw_frame_volume():
    many_one_day = [make_attempt(days_ago=0) for _ in range(50)]
    one_that_day = [make_attempt(days_ago=0)]
    assert compute_consistency(many_one_day, now=NOW)["active_days_in_window"] == compute_consistency(one_that_day, now=NOW)["active_days_in_window"]


# ---------------------------------------------------------------------
# Phase 10: skill improvement
# ---------------------------------------------------------------------

def test_improvement_insufficient_data_for_new_learner():
    result = compute_improvement([make_attempt()])
    assert result["data_quality"] == "insufficient"
    assert result["score"] == C.IMPROVEMENT_NEUTRAL_SCORE


def test_improvement_detects_positive_delta():
    attempts = [make_attempt(quality=50, days_ago=10 - i) for i in range(5)]
    attempts += [make_attempt(quality=90, days_ago=4 - i) for i in range(5)]
    result = compute_improvement(attempts)
    assert result["data_quality"] == "reliable"
    assert result["delta"] > 0
    assert result["score"] > C.IMPROVEMENT_NEUTRAL_SCORE


def test_improvement_no_divide_by_zero_with_missing_quality():
    attempts = [make_attempt(quality=None) for _ in range(10)]
    for a in attempts:
        a.gesture_quality_score = None
    result = compute_improvement(attempts)
    assert result["data_quality"] == "insufficient"


def test_improvement_ceiling_effect_not_penalized_heavily():
    attempts = [make_attempt(quality=98, days_ago=10 - i) for i in range(5)]
    attempts += [make_attempt(quality=98, days_ago=4 - i) for i in range(5)]
    result = compute_improvement(attempts)
    assert result["delta"] == 0
    assert result["score"] == C.IMPROVEMENT_NEUTRAL_SCORE


# ---------------------------------------------------------------------
# Phase 12-13: score components
# ---------------------------------------------------------------------

def test_gesture_accuracy_uses_quality_not_confidence():
    attempts = [make_attempt(quality=70, confidence=0.99) for _ in range(5)]
    result = gesture_accuracy_component(attempts)
    assert 65 <= result["score"] <= 75


def test_assessment_performance_does_not_use_gesture_quality():
    attempts = [make_attempt(correct=True, confidence=0.9, quality=10) for _ in range(5)]
    result = assessment_performance_component(attempts)
    assert result["score"] > 80


# ---------------------------------------------------------------------
# Phase 21: mastery
# ---------------------------------------------------------------------

def test_mastery_not_started_for_zero_attempts():
    assert compute_sign_mastery([])["mastery_state"] == "NOT_STARTED"


def test_mastery_never_mastered_from_one_attempt():
    result = compute_sign_mastery([make_attempt(correct=True, quality=100)])
    assert result["mastery_state"] != "MASTERED"


def test_mastery_needs_review_after_decline():
    old_good = [make_attempt(correct=True, days_ago=60 - i) for i in range(6)]
    recent_bad = [make_attempt(correct=False, days_ago=5 - i) for i in range(5)]
    result = compute_sign_mastery(old_good + recent_bad, now=NOW)
    assert result["mastery_state"] in ("NEEDS_REVIEW", "PRACTICING", "LEARNING")
