"""
Error-pattern analysis, backed by the database.

This is your original scripts/error_analysis.py, translated from "read one
shared assessment_history.json" to "query this user's AssessmentRecord rows."
Same analysis: frequently confused letter pairs, low-confidence letters,
letters needing immediate revision, and improving/declining/stable trends.

scripts/error_analysis.py still works standalone for local CLI experiments;
the API now uses this module instead.
"""
from collections import defaultdict
from typing import Dict

from sqlalchemy.orm import Session

from models import AssessmentRecord


def generate_insights(db: Session, user_id: int) -> Dict:
    records = (
        db.query(AssessmentRecord)
        .filter(AssessmentRecord.user_id == user_id)
        .order_by(AssessmentRecord.timestamp)
        .all()
    )

    if not records:
        return {
            "frequently_confused_pairs": {},
            "low_confidence_alphabets": [],
            "immediate_revision_required": [],
            "performance_trends": {},
        }

    confused_pairs = defaultdict(int)
    confidence_by_letter = defaultdict(list)
    attempts_by_letter = defaultdict(list)

    for r in records:
        if r.expected_gesture and r.predicted_gesture:
            confidence_by_letter[r.expected_gesture].append(r.confidence_score or 0.0)
            attempts_by_letter[r.expected_gesture].append(r.is_correct)
            if not r.is_correct:
                confused_pairs[f"{r.expected_gesture} -> {r.predicted_gesture}"] += 1

    sorted_pairs = dict(sorted(confused_pairs.items(), key=lambda x: x[1], reverse=True)[:3])

    low_confidence = [
        {"letter": letter, "avg_confidence": round(sum(c) / len(c), 2)}
        for letter, c in confidence_by_letter.items()
        if sum(c) / len(c) < 0.60
    ]

    revision_needed = []
    trends = {}
    for letter, attempts in attempts_by_letter.items():
        accuracy = sum(attempts) / len(attempts)
        if accuracy < 0.50:
            revision_needed.append(letter)

        if len(attempts) >= 4:
            half = len(attempts) // 2
            first_half_acc = sum(attempts[:half]) / half
            second_half_acc = sum(attempts[half:]) / len(attempts[half:])
            if second_half_acc > first_half_acc:
                trends[letter] = "Improving"
            elif second_half_acc < first_half_acc:
                trends[letter] = "Declining"
            else:
                trends[letter] = "Stable"
        else:
            trends[letter] = "Need more data"

    return {
        "frequently_confused_pairs": sorted_pairs,
        "low_confidence_alphabets": low_confidence,
        "immediate_revision_required": revision_needed,
        "performance_trends": trends,
    }
