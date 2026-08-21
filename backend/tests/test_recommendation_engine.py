"""
test_recommendation_engine.py
--------------------------------
Sprint 6 / Phase 34: recommendation engine tests using fake lessons and
attempts (no DB needed - build_recommendations is a pure function of
its inputs).
"""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.analytics import constants as C
from app.analytics.recommendation_engine import build_recommendations
from app.analytics.sign_metrics import compute_all_sign_metrics
from app.analytics.mastery import compute_sign_mastery
from app.analytics.confusion import compute_confusion_matrix

NOW = datetime(2026, 7, 30, tzinfo=timezone.utc)


def make_lesson(*, id, sign, mode="static", practice_enabled=True, recognition_available=True):
    return SimpleNamespace(
        id=id, sign=sign, recognition_mode=SimpleNamespace(value=mode),
        practice_enabled=practice_enabled, recognition_available=recognition_available,
    )


def make_attempt(*, sign, predicted=None, correct=True, days_ago=0, quality=80.0, state=None, lesson_id=1):
    predicted = predicted if predicted is not None else (sign if correct else "Z")
    return SimpleNamespace(
        created_at=NOW - timedelta(days=days_ago), expected_gesture=sign, predicted_gesture=predicted,
        is_correct=correct, confidence=0.8, stability_score=0.8, overall_score=0.7,
        gesture_quality_score=quality, assessment_state=state or ("CORRECT" if correct else "WRONG_GESTURE"),
        detected_issues=[], lesson_id=lesson_id,
    )


def _course_progress(lessons, not_started_ids):
    return {
        "course_id": "test-course",
        "lessons": [{"lesson_id": l.id, "status": "not_started" if l.id in not_started_ids else "completed", "mastery": {}} for l in lessons],
        "completed_count": len(lessons) - len(not_started_ids), "total_count": len(lessons),
    }


def _build(attempts, lessons, not_started_ids, lesson_progress_rows=None):
    lessons_by_sign = {l.sign: l for l in lessons}
    lessons_by_id = {l.id: l for l in lessons}
    all_signs = {l.sign for l in lessons}
    sign_metrics = compute_all_sign_metrics(attempts, all_signs)
    sign_mastery = {s: compute_sign_mastery([a for a in attempts if a.expected_gesture == s], now=NOW) for s in all_signs}
    confusion_pairs = compute_confusion_matrix(attempts, top_n=20)
    return build_recommendations(
        attempts=attempts, sign_metrics=sign_metrics, sign_mastery=sign_mastery,
        confusion_pairs=confusion_pairs, lessons_by_sign=lessons_by_sign, lessons_by_id=lessons_by_id,
        lesson_progress_rows=lesson_progress_rows or [], primary_course_progress=_course_progress(lessons, not_started_ids),
        now=NOW,
    )


def test_cold_start_returns_learning_path_recommendations_only():
    lessons = [make_lesson(id=i, sign=chr(65 + i)) for i in range(5)]
    result = _build(attempts=[], lessons=lessons, not_started_ids={0, 1, 2, 3, 4})
    assert result["cold_start"] is True
    assert all(r["basis"] == "learning_path" for r in result["recommendations"])
    assert 3 <= len(result["recommendations"]) <= 5


def test_weak_sign_recommendation_appears_for_low_accuracy_sign():
    lessons = [make_lesson(id=1, sign="M")]
    attempts = [make_attempt(sign="M", correct=False, days_ago=i) for i in range(5)]
    result = _build(attempts, lessons, not_started_ids=set())
    types = [r["type"] for r in result["recommendations"]]
    assert "PRACTICE_WEAK_SIGN" in types


def test_confusion_recommendation_mentions_confused_sign():
    """Use exactly 2 confused attempts (below MIN_ATTEMPTS_FOR_RELIABLE_STATE,
    so no PRACTICE_WEAK_SIGN candidate forms for 'M' and doesn't win the
    per-sign diversity slot) - isolates the REVIEW_CONFUSED_SIGNS candidate.
    A third, unrelated attempt keeps total meaningful attempts at 3 so this
    doesn't trigger cold-start."""
    lessons = [make_lesson(id=1, sign="M"), make_lesson(id=2, sign="N"), make_lesson(id=3, sign="A")]
    attempts = [make_attempt(sign="M", predicted="N", correct=False, days_ago=i) for i in range(2)]
    attempts.append(make_attempt(sign="A", correct=True, days_ago=0))
    result = _build(attempts, lessons, not_started_ids=set())
    matching = [r for r in result["recommendations"] if r["type"] == "REVIEW_CONFUSED_SIGNS" and r["sign"] == "M"]
    assert matching, result["recommendations"]
    assert "N" in matching[0]["reason"]


def test_dynamic_sign_never_recommended_for_ai_practice():
    """A dynamic sign (e.g. J/Z) must never appear as a PRACTICE_WEAK_SIGN,
    REVIEW_CONFUSED_SIGNS, IMPROVE_STABILITY, or REVISIT_LESSON candidate -
    it can't be AI-assessed in the first place (Phase 16's hard rule)."""
    lessons = [make_lesson(id=1, sign="J", mode="dynamic", practice_enabled=False, recognition_available=False)]
    attempts = [make_attempt(sign="J", correct=False, days_ago=i) for i in range(6)]
    result = _build(attempts, lessons, not_started_ids=set())
    ai_practice_types = {"PRACTICE_WEAK_SIGN", "REVIEW_CONFUSED_SIGNS", "IMPROVE_STABILITY", "REVISIT_LESSON"}
    for r in result["recommendations"]:
        if r["sign"] == "J":
            assert r["type"] not in ai_practice_types


def test_recommendation_diversity_caps_per_type():
    lessons = [make_lesson(id=i, sign=chr(65 + i)) for i in range(10)]
    attempts = []
    for i in range(10):
        sign = chr(65 + i)
        attempts += [make_attempt(sign=sign, correct=False, days_ago=j) for j in range(5)]
    result = _build(attempts, lessons, not_started_ids=set())
    types = [r["type"] for r in result["recommendations"]]
    from collections import Counter
    counts = Counter(types)
    assert all(c <= C.RECOMMENDATION_MAX_PER_TYPE for c in counts.values())


def test_recommendation_ranking_sorted_by_priority_within_diversity_constraints():
    lessons = [make_lesson(id=1, sign="M"), make_lesson(id=2, sign="N")]
    # M: very weak (0% recent accuracy). N: mildly weak (60%).
    attempts = [make_attempt(sign="M", correct=False, days_ago=i) for i in range(5)]
    attempts += [make_attempt(sign="N", correct=(i < 3), days_ago=i) for i in range(5)]
    result = _build(attempts, lessons, not_started_ids=set())
    weak = [r for r in result["recommendations"] if r["type"] == "PRACTICE_WEAK_SIGN"]
    if len(weak) >= 2:
        assert weak[0]["priority"] >= weak[1]["priority"]


def test_recommendations_never_repeat_same_sign_twice():
    lessons = [make_lesson(id=1, sign="M")]
    attempts = [make_attempt(sign="M", predicted="N", correct=False, days_ago=i) for i in range(6)]
    result = _build(attempts, lessons, not_started_ids=set())
    signs = [r["sign"] for r in result["recommendations"] if r["sign"] is not None]
    assert len(signs) == len(set(signs))
