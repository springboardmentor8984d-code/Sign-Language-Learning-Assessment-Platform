"""
AnalyticsService -- derives all learner-facing analytics purely from the
`attempts` table (plus `practice_sessions` for session counts / streaks).
Kept as pure read-side aggregation so it can be swapped for a materialized
view / warehouse job later without touching the API layer.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.attempt import Attempt
from app.models.practice_session import PracticeSession


class AnalyticsService:
    def get_summary(self, db: Session, user_id: str, recent_limit: int = 10, trend_days: int = 14) -> dict:
        attempts: List[Attempt] = (
            db.query(Attempt)
            .filter(Attempt.user_id == user_id)
            .order_by(Attempt.created_at.asc())
            .all()
        )

        total_attempts = len(attempts)
        total_correct = sum(1 for a in attempts if a.is_correct)
        overall_accuracy = (total_correct / total_attempts) if total_attempts else 0.0
        average_confidence = (
            sum(a.confidence for a in attempts) / total_attempts if total_attempts else 0.0
        )
        average_inference_time = (
            sum(a.inference_time for a in attempts) / total_attempts if total_attempts else 0.0
        )

        today = datetime.utcnow().date()
        todays_attempts = [a for a in attempts if a.created_at.date() == today]
        todays_accuracy = (
            sum(1 for a in todays_attempts if a.is_correct) / len(todays_attempts)
            if todays_attempts
            else 0.0
        )

        practice_sessions = db.query(func.count(PracticeSession.id)).filter(
            PracticeSession.user_id == user_id
        ).scalar() or 0

        daily_streak = self._compute_daily_streak(attempts)

        per_letter = self._per_letter_stats(attempts)
        weakest = sorted(
            [s for s in per_letter if s["attempts"] >= 1], key=lambda s: s["accuracy"]
        )[:5]
        strongest = sorted(
            [s for s in per_letter if s["attempts"] >= 1], key=lambda s: -s["accuracy"]
        )[:5]

        mistake_distribution: Dict[str, int] = defaultdict(int)
        for a in attempts:
            if not a.is_correct:
                mistake_distribution[a.expected_label] += 1
        most_mistaken = sorted(
            (
                {
                    "label": label,
                    "attempts": next((s["attempts"] for s in per_letter if s["label"] == label), 0),
                    "correct": next((s["correct"] for s in per_letter if s["label"] == label), 0),
                    "accuracy": next((s["accuracy"] for s in per_letter if s["label"] == label), 0.0),
                }
                for label in mistake_distribution
            ),
            key=lambda s: -mistake_distribution[s["label"]],
        )[:5]

        recent = [
            {
                "expected_label": a.expected_label,
                "predicted_label": a.predicted_label,
                "confidence": a.confidence,
                "is_correct": a.is_correct,
                "created_at": a.created_at.isoformat(),
            }
            for a in list(reversed(attempts))[:recent_limit]
        ]

        trend = self._accuracy_trend(attempts, trend_days)

        return {
            "total_attempts": total_attempts,
            "overall_accuracy": overall_accuracy,
            "average_confidence": average_confidence,
            "average_inference_time": average_inference_time,
            "todays_accuracy": todays_accuracy,
            "practice_sessions": practice_sessions,
            "daily_streak": daily_streak,
            "weakest_letters": weakest,
            "strongest_letters": strongest,
            "most_mistaken_letters": most_mistaken,
            "recent_attempts": recent,
            "accuracy_trend": trend,
            "mistake_distribution": dict(mistake_distribution),
        }

    # ------------------------------------------------------------------ #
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
                "accuracy": (counts["correct"] / counts["attempts"]) if counts["attempts"] else 0.0,
            }
            for label, counts in buckets.items()
        ]

    @staticmethod
    def _compute_daily_streak(attempts: List[Attempt]) -> int:
        if not attempts:
            return 0
        practiced_days = {a.created_at.date() for a in attempts}
        streak = 0
        cursor = datetime.utcnow().date()
        while cursor in practiced_days:
            streak += 1
            cursor -= timedelta(days=1)
        return streak

    @staticmethod
    def _accuracy_trend(attempts: List[Attempt], trend_days: int) -> List[dict]:
        by_day: Dict[str, List[Attempt]] = defaultdict(list)
        for a in attempts:
            by_day[a.created_at.date().isoformat()].append(a)

        today = datetime.utcnow().date()
        points = []
        for offset in range(trend_days - 1, -1, -1):
            day = (today - timedelta(days=offset)).isoformat()
            day_attempts = by_day.get(day, [])
            n = len(day_attempts)
            points.append(
                {
                    "date": day,
                    "accuracy": (sum(1 for a in day_attempts if a.is_correct) / n) if n else 0.0,
                    "average_confidence": (sum(a.confidence for a in day_attempts) / n) if n else 0.0,
                    "attempts": n,
                }
            )
        return points
