"""
error_patterns.py
--------------------
Sprint 6 / Phase 5: aggregates recurring issues from
`AssessmentRecord.detected_issues` - the real, per-attempt list Sprint
5's assessment engine already writes (category/finger/severity/message
per deviation - see app/ai/assessment/feedback_rules.py::CATEGORIES).

This module NEVER invents a category. It only counts and summarizes
categories the engine itself already assigned - if Sprint 5 didn't
confidently detect an issue, there's no row for it here to aggregate.
"""

from collections import defaultdict

from app.analytics import constants as C
from app.analytics.sign_metrics import meaningful_attempts


def _trend_for_category(occurrences_chronological: list[dict]) -> str:
    """
    Phase 5's `trend` field: compares the first half's occurrence rate
    (occurrences per meaningful attempt in that half) against the
    second half's. Needs a minimum sample to say anything - otherwise
    INSUFFICIENT_DATA, never a guess.
    """
    n = len(occurrences_chronological)
    if n < C.TREND_MIN_ATTEMPTS_PER_HALF * 2:
        return "INSUFFICIENT_DATA"

    mid = n // 2
    first_half = occurrences_chronological[:mid]
    second_half = occurrences_chronological[mid:]
    first_rate = sum(o["hit"] for o in first_half) / len(first_half)
    second_rate = sum(o["hit"] for o in second_half) / len(second_half)
    delta = second_rate - first_rate

    if delta <= -0.15:
        return "improving"  # fewer occurrences per attempt recently
    if delta >= 0.15:
        return "worsening"
    return "stable"


def compute_error_patterns(attempts: list, *, top_n: int = 8) -> list[dict]:
    """
    Returns a list of:
      {"error_type": "THUMB_POSITION", "count": 8, "affected_signs": ["A","S"], "trend": "improving"}
    sorted by count descending. Only meaningful attempts contribute
    (Phase 5 implicitly relies on Phase 6's same "don't count noise"
    principle - an UNSTABLE/NO_HAND frame's issues, if any, aren't a
    claim about the learner's hand shape).
    """
    relevant = meaningful_attempts(attempts)
    if not relevant:
        return []

    chronological = sorted(relevant, key=lambda a: a.created_at)

    counts: dict[str, int] = defaultdict(int)
    affected_signs: dict[str, set] = defaultdict(set)
    per_category_occurrence: dict[str, list[dict]] = defaultdict(list)

    for attempt in chronological:
        issues = attempt.detected_issues or []
        categories_this_attempt = set()
        for issue in issues:
            category = issue.get("category")
            if not category:
                continue
            counts[category] += 1
            affected_signs[category].add(attempt.expected_gesture)
            categories_this_attempt.add(category)

        # Record a hit/miss for every category seen so far, for THIS
        # attempt, so the trend comparison is apples-to-apples (an
        # attempt with no issue for category X is a real "0" data point
        # for X's rate, not an absence).
        for category in list(counts.keys()):
            per_category_occurrence[category].append({"hit": 1 if category in categories_this_attempt else 0})

    patterns = []
    for category, count in counts.items():
        patterns.append({
            "error_type": category,
            "count": count,
            "affected_signs": sorted(affected_signs[category]),
            "trend": _trend_for_category(per_category_occurrence[category]),
        })

    patterns.sort(key=lambda p: p["count"], reverse=True)
    return patterns[:top_n]
