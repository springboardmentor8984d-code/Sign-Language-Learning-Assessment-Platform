"""
needs_attention.py
---------------------
Sprint 7 / Phase 6: explainable "does this learner need staff
attention" classification, built ENTIRELY from data other analytics
modules already compute (sign_metrics, progress_trends, consistency,
error_patterns, confusion) - no new database query, no duplicated
formula, no single arbitrary composite score.

Returns a list of REASONS, not a score - each reason maps to exactly
one documented, configurable threshold in constants.py. A learner can
trigger zero, one, or several reasons; `needs_attention` is simply
"len(reasons) > 0". This is a deliberate design choice (Phase 6's
explicit instruction) - a single score would hide WHY a learner was
flagged, which is the whole point of a human (instructor/trainer)
being asked to look.
"""

from app.analytics import constants as C


def compute_needs_attention(
    *, sign_metrics: dict[str, dict], trend_30d: dict, consistency: dict,
    error_patterns: list[dict], confusions: list[dict], days_since_last_practice: int | None,
) -> dict:
    """
    sign_metrics: {sign: compute_sign_metrics() result} for every sign (from AnalyticsService._load + compute_all_sign_metrics)
    trend_30d: compute_trend() result
    consistency: compute_consistency() result
    error_patterns: compute_error_patterns() result (list)
    confusions: compute_confusion_matrix() result (list)
    days_since_last_practice: None if the learner has never practiced at all
                               (handled separately - "no data" is not "inactive")
    """
    reasons: list[str] = []

    weak_signs = sorted(sign for sign, m in sign_metrics.items() if m["state"] == "WEAK")
    if len(weak_signs) >= C.NEEDS_ATTENTION_MIN_WEAK_SIGNS:
        reasons.append(
            f"{len(weak_signs)} signs are currently WEAK ({', '.join(weak_signs[:5])}"
            f"{'...' if len(weak_signs) > 5 else ''})."
        )

    if trend_30d.get("direction") == "DECLINING":
        reasons.append(
            f"Performance trend over the last 30 days is declining "
            f"(recent average {trend_30d.get('recent_average_score')}% vs "
            f"earlier average {trend_30d.get('early_average_score')}%)."
        )

    has_practiced = days_since_last_practice is not None
    if has_practiced and consistency.get("score") is not None and consistency["score"] < C.NEEDS_ATTENTION_CONSISTENCY_MIN:
        reasons.append(
            f"Practice consistency is low ({consistency['score']}/100 over the last "
            f"{consistency['window_days']} days)."
        )

    if days_since_last_practice is not None and days_since_last_practice >= C.NEEDS_ATTENTION_INACTIVITY_DAYS:
        reasons.append(f"No meaningful practice session in the last {days_since_last_practice} days.")

    for pattern in error_patterns:
        if pattern["count"] >= C.NEEDS_ATTENTION_ERROR_PATTERN_MIN_COUNT and pattern.get("trend") != "improving":
            signs = ", ".join(pattern.get("affected_signs", [])[:5])
            reasons.append(
                f"Recurring '{pattern['error_type']}' feedback ({pattern['count']} occurrences"
                f"{', signs: ' + signs if signs else ''})."
            )
            break  # one recurring-feedback reason is enough signal - avoid listing every category

    for pair in confusions:
        if pair["count"] >= C.NEEDS_ATTENTION_CONFUSION_MIN_COUNT:
            reasons.append(f"Frequently confuses '{pair['expected']}' with '{pair['predicted']}' ({pair['count']} times).")
            break

    low_quality_signs = sorted(
        sign for sign, m in sign_metrics.items()
        if m["attempts"] >= C.NEEDS_ATTENTION_LOW_QUALITY_MIN_ATTEMPTS
        and m["average_gesture_quality"] is not None
        and m["average_gesture_quality"] < C.NEEDS_ATTENTION_LOW_QUALITY_THRESHOLD
    )
    if low_quality_signs:
        reasons.append(
            f"Gesture quality has stayed below {C.NEEDS_ATTENTION_LOW_QUALITY_THRESHOLD:.0f}/100 for "
            f"{len(low_quality_signs)} sign(s) ({', '.join(low_quality_signs[:5])})."
        )

    return {"needs_attention": len(reasons) > 0, "reasons": reasons}
