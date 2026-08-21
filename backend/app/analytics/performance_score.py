"""
performance_score.py
-----------------------
Sprint 6 / Phases 11-15: the five 0-100 score components and the final
SRS-weighted performance score. Full documentation of every formula
lives in docs/performance_scoring.md - this module is the executable
version of that document; keep them in sync if either changes.

Component summary (each 0-100):
  gesture_accuracy         (40%) - Phase 13: avg gesture_quality_score,
                                    blended recent + all-time.
  assessment_performance    (25%) - Phase 12: correctness rate + classifier
                                    confidence - deliberately NOT
                                    gesture_quality_score, to avoid
                                    double-counting with the component above.
  lesson_completion          (15%) - Phase 11: content engagement %,
                                    reused directly from LearningPathService.
  practice_consistency        (10%) - Phase 9's consistency score.
  skill_improvement_rate       (10%) - Phase 10's improvement score.
"""

from app.analytics import constants as C
from app.analytics.consistency import compute_consistency
from app.analytics.improvement import compute_improvement
from app.analytics.sign_metrics import meaningful_attempts


def gesture_accuracy_component(attempts: list) -> dict:
    """
    Phase 13: NOT the RandomForest classification probability - purely
    `gesture_quality_score` (Sprint 5's geometry-derived metric).
    Aggregation: 60% recent-window average + 40% all-meaningful-attempts
    average (weights in constants.py), so a handful of very recent
    attempts can't swing the whole component, while recent performance
    still counts for more than the learner's very first, roughest
    attempts.
    """
    relevant = sorted(meaningful_attempts(attempts), key=lambda a: a.created_at)
    qualities_all = [a.gesture_quality_score for a in relevant if a.gesture_quality_score is not None]
    if not qualities_all:
        return {"score": None, "sample_size": 0}

    recent = relevant[-C.RECENT_WINDOW_LARGE:]
    qualities_recent = [a.gesture_quality_score for a in recent if a.gesture_quality_score is not None]

    all_time_avg = sum(qualities_all) / len(qualities_all)
    recent_avg = sum(qualities_recent) / len(qualities_recent) if qualities_recent else all_time_avg

    score = round(
        C.GESTURE_ACCURACY_RECENT_WEIGHT * recent_avg + C.GESTURE_ACCURACY_ALL_TIME_WEIGHT * all_time_avg, 2
    )
    return {"score": min(max(score, 0.0), 100.0), "sample_size": len(qualities_all)}


def assessment_performance_component(attempts: list) -> dict:
    """
    Phase 12: correctness rate + classifier confidence - the "did they
    get it right, and was the model sure" signal, kept deliberately
    separate from HOW geometrically clean the hand shape was (that's
    gesture_accuracy_component above). Documented distinction:
    `overall_score` on AssessmentRecord already blends quality in, so
    it is NOT used here - only `is_correct` and `confidence` are.
    """
    relevant = meaningful_attempts(attempts)
    if not relevant:
        return {"score": None, "sample_size": 0}

    accuracy_rate = sum(1 for a in relevant if a.is_correct) / len(relevant)
    confidences = [a.confidence for a in relevant if a.confidence is not None]
    avg_confidence = sum(confidences) / len(confidences) if confidences else accuracy_rate  # fall back to accuracy if no confidence recorded

    score = round(
        C.ASSESSMENT_PERFORMANCE_ACCURACY_WEIGHT * (accuracy_rate * 100)
        + C.ASSESSMENT_PERFORMANCE_CONFIDENCE_WEIGHT * (avg_confidence * 100),
        2,
    )
    return {"score": min(max(score, 0.0), 100.0), "sample_size": len(relevant)}


def lesson_completion_component(course_progress_summaries: list[dict]) -> dict:
    """
    Phase 11: reuses LearningPathService.get_course_progress()'s
    completed_count/total_count directly - NOT reimplemented here.
    `course_progress_summaries` is a list of that method's return dicts
    (one per course the platform offers). Dynamic signs never block
    completion because get_course_progress()'s completion rule is
    "viewed OR attempted", identical for static and dynamic lessons.
    """
    total = sum(c["total_count"] for c in course_progress_summaries)
    completed = sum(c["completed_count"] for c in course_progress_summaries)
    if total == 0:
        return {"score": None, "completed_count": 0, "total_count": 0}
    score = round((completed / total) * 100, 2)
    return {"score": score, "completed_count": completed, "total_count": total}


def practice_consistency_component(attempts: list) -> dict:
    result = compute_consistency(attempts)
    return {"score": result["score"], **{k: v for k, v in result.items() if k != "score"}}


def skill_improvement_component(attempts: list) -> dict:
    result = compute_improvement(attempts)
    return {"score": result["score"], "data_quality": result["data_quality"]}


def weighted_sum(components: dict) -> float:
    """
    Phase 14/35: the exact SRS formula, isolated as a pure function so
    it can be tested directly and deterministically against known
    inputs (see tests/test_performance_score.py::test_exact_srs_formula),
    independent of any attempt-derivation logic above.

    Performance Score =
        0.40 x gesture_accuracy + 0.25 x assessment_performance
      + 0.15 x lesson_completion + 0.10 x practice_consistency
      + 0.10 x skill_improvement_rate
    """
    total = sum(C.PERFORMANCE_WEIGHTS[name] * components[name] for name in C.PERFORMANCE_WEIGHTS)
    return round(min(max(total, 0.0), 100.0), 4)


def compute_performance_score(*, attempts: list, course_progress_summaries: list[dict]) -> dict:
    """
    Phase 14: the exact weighted formula. Phase 15: missing components
    are NEVER silently treated as 0 (which would unfairly punish a
    learner who e.g. hasn't started any course yet but has practiced
    plenty) - a missing component falls back to a neutral 50 and is
    listed in `missing_components`, and `data_quality` reflects whether
    the overall number should be trusted.
    """
    ga = gesture_accuracy_component(attempts)
    ap = assessment_performance_component(attempts)
    lc = lesson_completion_component(course_progress_summaries)
    pc = practice_consistency_component(attempts)
    si = skill_improvement_component(attempts)

    raw_components = {
        "gesture_accuracy": ga["score"], "assessment_performance": ap["score"],
        "lesson_completion": lc["score"], "practice_consistency": pc["score"],
        "skill_improvement_rate": si["score"],
    }

    missing_components = [name for name, value in raw_components.items() if value is None]
    effective_components = {
        name: (value if value is not None else C.IMPROVEMENT_NEUTRAL_SCORE)
        for name, value in raw_components.items()
    }

    overall_score = weighted_sum(effective_components)

    meaningful_count = len(meaningful_attempts(attempts))
    active_days = pc.get("active_days_in_window", 0)

    if meaningful_count == 0:
        data_quality = "insufficient"
    elif (
        meaningful_count < C.MIN_MEANINGFUL_ATTEMPTS_FOR_RELIABLE_SCORE
        or active_days < C.MIN_ACTIVE_DAYS_FOR_RELIABLE_SCORE
        or missing_components
    ):
        data_quality = "partial"
    else:
        data_quality = "reliable"

    return {
        "overall_score": round(overall_score, 2),
        "components": {name: round(v, 2) for name, v in effective_components.items()},
        "raw_components": raw_components,  # None where genuinely unmeasured, for transparency
        "data_quality": data_quality,
        "missing_components": missing_components,
        "meaningful_attempts": meaningful_count,
        "performance_score_version": C.PERFORMANCE_SCORE_VERSION,
    }
