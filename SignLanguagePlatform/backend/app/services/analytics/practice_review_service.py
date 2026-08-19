"""
PracticeReviewService -- builds the "Practice Review" screen payload shown
after a practice session ends.

Reuses the same `attempts` table as AnalyticsService (no duplicate data
source) but summarizes at the session/attempt-sequence level rather than
the all-time-history level, and derives recommendations purely from real
measured accuracy -- never a hardcoded list.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.attempt import Attempt


class PracticeReviewService:
    def get_review(
        self,
        db: Session,
        user_id: str,
        session_id: Optional[str] = None,
        recent_limit: int = 50,
        recommend_count: int = 5,
    ) -> dict:
        query = db.query(Attempt).filter(Attempt.user_id == user_id)
        if session_id:
            query = query.filter(Attempt.session_id == session_id)
        attempts: List[Attempt] = query.order_by(Attempt.created_at.asc()).limit(recent_limit * 4).all()
        attempts = attempts[-recent_limit:] if recent_limit else attempts

        total = len(attempts)
        correct = [a for a in attempts if a.is_correct]
        incorrect = [a for a in attempts if not a.is_correct]

        overall_score = self._overall_score(attempts)

        confidence_trend = [
            {
                "attempt_number": i + 1,
                "confidence": a.stable_confidence if a.stable_confidence is not None else a.confidence,
                "is_correct": a.is_correct,
                "created_at": a.created_at.isoformat(),
            }
            for i, a in enumerate(attempts)
        ]

        mistake_counter: Counter = Counter()
        for a in incorrect:
            mistake_counter[f"{a.expected_label} -> {a.predicted_label}"] += 1
        common_mistakes = [
            {"mistake": mistake, "count": count} for mistake, count in mistake_counter.most_common(5)
        ]

        per_letter = self._per_letter_stats(attempts)
        weakest_gestures = sorted(per_letter, key=lambda s: s["accuracy"])[:recommend_count]
        recommended_next = [g["label"] for g in weakest_gestures]

        gesture_feedback: Dict[str, List[str]] = defaultdict(list)
        for a in incorrect:
            if a.feedback_json:
                import json

                try:
                    items = json.loads(a.feedback_json)
                    for item in items:
                        msg = item.get("message") if isinstance(item, dict) else None
                        if msg:
                            gesture_feedback[a.expected_label].append(msg)
                except (ValueError, TypeError):
                    continue

        return {
            "session_id": session_id,
            "overall_score": overall_score,
            "total_attempts": total,
            "correct_attempts": len(correct),
            "incorrect_attempts": len(incorrect),
            "confidence_trend": confidence_trend,
            "most_common_mistakes": common_mistakes,
            "gesture_specific_feedback": {k: list(dict.fromkeys(v))[:3] for k, v in gesture_feedback.items()},
            "weakest_gestures": weakest_gestures,
            "recommended_next_gestures": recommended_next,
        }

    # ------------------------------------------------------------------ #
    @staticmethod
    def _overall_score(attempts: List[Attempt]) -> float:
        if not attempts:
            return 0.0
        scored = [a.overall_assessment_score for a in attempts if a.overall_assessment_score is not None]
        if scored:
            return round(sum(scored) / len(scored), 2)
        # Fall back to a simple accuracy-based percentage for legacy
        # manual-flow attempts that predate the extended scoring columns.
        correct = sum(1 for a in attempts if a.is_correct)
        return round((correct / len(attempts)) * 100.0, 2)

    @staticmethod
    def _per_letter_stats(attempts: List[Attempt]) -> List[dict]:
        buckets: Dict[str, Dict[str, int]] = defaultdict(lambda: {"attempts": 0, "correct": 0})
        for a in attempts:
            buckets[a.expected_label]["attempts"] += 1
            if a.is_correct:
                buckets[a.expected_label]["correct"] += 1
        return [
            {
                "label": label,
                "attempts": counts["attempts"],
                "correct": counts["correct"],
                "accuracy": round((counts["correct"] / counts["attempts"]) * 100.0, 1)
                if counts["attempts"]
                else 0.0,
            }
            for label, counts in buckets.items()
            if counts["attempts"] > 0
        ]
