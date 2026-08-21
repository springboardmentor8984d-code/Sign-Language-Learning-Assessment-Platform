"""
confusion.py
--------------
Sprint 6 / Phase 6: learner-level gesture confusion statistics -
"expected A, predicted B, count = 6" - built purely from
`AssessmentRecord.expected_gesture` / `predicted_gesture`.

Only MEANINGFUL, INCORRECT attempts contribute (Phase 6's explicit
instruction: unstable/no-hand frames are never gesture confusion - and
a CORRECT attempt has expected == predicted by definition, so it
wouldn't add anything to a confusion matrix anyway).
"""

from collections import defaultdict

from app.analytics.sign_metrics import meaningful_attempts


def compute_confusion_matrix(attempts: list, *, top_n: int = 10) -> list[dict]:
    """
    Returns a flat, structured list (not a dense NxN matrix - most
    cells would be zero for one learner's history):
      [{"expected": "M", "predicted": "N", "count": 4}, ...]
    sorted by count descending.
    """
    relevant = [
        a for a in meaningful_attempts(attempts)
        if not a.is_correct and a.predicted_gesture
    ]

    pair_counts: dict[tuple[str, str], int] = defaultdict(int)
    for a in relevant:
        pair_counts[(a.expected_gesture, a.predicted_gesture)] += 1

    pairs = [
        {"expected": expected, "predicted": predicted, "count": count}
        for (expected, predicted), count in pair_counts.items()
    ]
    pairs.sort(key=lambda p: p["count"], reverse=True)
    return pairs[:top_n]


def confusion_count_for_sign(confusion_pairs: list[dict], sign: str) -> int:
    """Total times this sign was involved in a confusion, as EITHER the
    expected or the predicted side - used by the recommendation engine's
    confusion-weakness factor (Phase 18)."""
    return sum(p["count"] for p in confusion_pairs if p["expected"] == sign or p["predicted"] == sign)
