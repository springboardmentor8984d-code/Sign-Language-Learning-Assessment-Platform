"""
progress_service.py
----------------------
Sprint 3: reads from PostgreSQL (AssessmentRepository) instead of
reports/attempts_log.json. All queries are now genuinely scoped to
one user_id - the single-tenant "everyone's attempts are global"
assumption from Sprint 1/2's JSON storage is gone.

Query efficiency (Phase 18): AssessmentRepository.list_all_for_user()
is ONE indexed query (ix_assessment_records_user_created) that returns
every attempt for a user; all the aggregation below (accuracy,
weakest/strongest signs, streak, bucketed trend) happens in Python on
that single result set - not a query per sign, not a query per bucket.
This is deliberately not pushed further into SQL (e.g. GROUP BY
expected_gesture) because the existing, already-tested Sprint 1/2
aggregation logic is low-risk to keep as-is, and a user's attempt
history is not large enough for that to matter - see
docs/database_architecture.md's Phase 18 note.
"""

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.repositories.assessment_repository import AssessmentRepository


class ProgressService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = AssessmentRepository(db)

    def get_sign_accuracy(self, user_id: str, sign: str) -> float:
        """Accuracy for one specific expected sign, across every attempt this user has made."""
        return self.repo.get_sign_accuracy(user_id, sign)

    def get_session_review(self, user_id: str, session_id: str) -> dict:
        """Task 2 (Yesterday): Practice Review Screen data, scoped to one practice session."""
        session_attempts = [a for a in self.repo.list_all_for_user(user_id) if a.session_id == session_id]

        if not session_attempts:
            return {
                "session_id": session_id, "overall_score_percent": 0.0,
                "correct_gestures": [], "incorrect_gestures": [],
                "confidence_trend": [], "most_common_mistakes": [],
                "gesture_feedback": [], "recommended_next_gestures": [],
            }

        session_attempts.sort(key=lambda a: a.created_at)

        total = len(session_attempts)
        correct_count = sum(1 for a in session_attempts if a.is_correct)
        overall_score = round((correct_count / total) * 100, 2)

        correct_gestures = [a.expected_gesture for a in session_attempts if a.is_correct]
        incorrect_gestures = [a.expected_gesture for a in session_attempts if not a.is_correct]

        confidence_trend = [
            {"attempt": i + 1, "confidence": a.confidence}
            for i, a in enumerate(session_attempts)
        ]

        mistake_counts = defaultdict(int)
        for a in session_attempts:
            if not a.is_correct:
                mistake_counts[a.expected_gesture] += 1
        most_common_mistakes = sorted(mistake_counts.items(), key=lambda kv: kv[1], reverse=True)
        most_common_mistakes = [{"sign": s, "mistakes": c} for s, c in most_common_mistakes]

        gesture_feedback = [
            {
                "attempt": i + 1,
                "expected": a.expected_gesture,
                "predicted": a.predicted_gesture,
                "correct": a.is_correct,
                "feedback": a.feedback or [],
            }
            for i, a in enumerate(session_attempts)
        ]

        if most_common_mistakes:
            recommended = [m["sign"] for m in most_common_mistakes[:3]]
        else:
            dashboard = self.get_dashboard(user_id)
            recommended = [w["sign"] for w in dashboard["weakest_alphabets"][:3]]

        return {
            "session_id": session_id,
            "overall_score_percent": overall_score,
            "correct_gestures": correct_gestures,
            "incorrect_gestures": incorrect_gestures,
            "confidence_trend": confidence_trend,
            "most_common_mistakes": most_common_mistakes,
            "gesture_feedback": gesture_feedback,
            "recommended_next_gestures": recommended,
        }

    def get_dashboard(self, user_id: str, recent_limit: int = 10) -> dict:
        attempts = self.repo.list_all_for_user(user_id)

        if not attempts:
            return {
                "total_attempts": 0, "accuracy_percent": 0.0,
                "most_mistaken_alphabets": [], "strongest_alphabets": [],
                "weakest_alphabets": [], "daily_practice_streak": 0,
                "average_confidence": None, "recent_practice_history": [],
                "alphabet_coverage": self._alphabet_coverage({}),
            }

        total = len(attempts)
        correct = sum(1 for a in attempts if a.is_correct)
        accuracy_pct = round((correct / total) * 100, 2)

        per_sign_total = defaultdict(int)
        per_sign_correct = defaultdict(int)
        mistake_counts = defaultdict(int)
        for a in attempts:
            sign = a.expected_gesture
            per_sign_total[sign] += 1
            if a.is_correct:
                per_sign_correct[sign] += 1
            else:
                mistake_counts[sign] += 1

        per_sign_accuracy = {
            sign: round(per_sign_correct[sign] / per_sign_total[sign], 4)
            for sign in per_sign_total
        }
        sorted_by_accuracy = sorted(per_sign_accuracy.items(), key=lambda kv: kv[1])
        weakest = [{"sign": s, "accuracy": a} for s, a in sorted_by_accuracy[:5]]
        strongest = [{"sign": s, "accuracy": a} for s, a in sorted_by_accuracy[::-1][:5]]

        most_mistaken = sorted(mistake_counts.items(), key=lambda kv: kv[1], reverse=True)[:5]
        most_mistaken = [{"sign": s, "mistakes": c} for s, c in most_mistaken]

        confidences = [a.confidence for a in attempts if a.confidence is not None]
        avg_confidence = round(sum(confidences) / len(confidences), 4) if confidences else None

        streak = self._compute_streak(attempts)

        recent = sorted(attempts, key=lambda a: a.created_at, reverse=True)[:recent_limit]
        recent = [
            {
                "session_id": a.session_id, "lesson_id": a.lesson_id, "expected_sign": a.expected_gesture,
                "predicted_sign": a.predicted_gesture, "correct": a.is_correct, "confidence": a.confidence,
                "timestamp": a.created_at.isoformat(),
            }
            for a in recent
        ]

        return {
            "total_attempts": total,
            "accuracy_percent": accuracy_pct,
            "most_mistaken_alphabets": most_mistaken,
            "strongest_alphabets": strongest,
            "weakest_alphabets": weakest,
            "daily_practice_streak": streak,
            "average_confidence": avg_confidence,
            "recent_practice_history": recent,
            "alphabet_coverage": self._alphabet_coverage(per_sign_total),
        }

    def _alphabet_coverage(self, per_sign_total: dict) -> dict:
        """
        Phase 17: explicit unattempted vs. attempted breakdown across
        the full A-Z course, so the dashboard can show "8 of 26 letters
        practiced" instead of unattempted letters silently not
        appearing anywhere.
        """
        try:
            from app.content.course_service import CourseService
            all_signs = {l.sign for l in CourseService(self.db).get_all_lessons()}
        except Exception:
            all_signs = set()  # content layer unavailable - degrade gracefully, not a crash

        attempted_signs = set(per_sign_total.keys())
        return {
            "total_letters": len(all_signs) or None,
            "attempted_letters": len(attempted_signs & all_signs) if all_signs else len(attempted_signs),
            "unattempted_letters": sorted(all_signs - attempted_signs) if all_signs else [],
        }

    def get_assessment_report(self, user_id: str) -> dict:
        """Task 2 (Monday): Assessment Report Generator data."""
        attempts = self.repo.list_all_for_user(user_id)

        if not attempts:
            return {
                "total_assessment_attempts": 0, "correct_attempts": 0, "incorrect_attempts": 0,
                "overall_assessment_score_percent": 0.0, "gesture_wise_performance": {},
                "most_difficult_gestures": [], "average_confidence": None,
                "average_response_time_seconds": None, "improvement_trend": [],
                "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }

        total = len(attempts)
        correct_count = sum(1 for a in attempts if a.is_correct)
        incorrect_count = total - correct_count
        overall_score = round((correct_count / total) * 100, 2)

        per_sign_total = defaultdict(int)
        per_sign_correct = defaultdict(int)
        for a in attempts:
            per_sign_total[a.expected_gesture] += 1
            if a.is_correct:
                per_sign_correct[a.expected_gesture] += 1

        gesture_wise = {
            sign: round(per_sign_correct[sign] / per_sign_total[sign], 4)
            for sign in per_sign_total
        }
        most_difficult = sorted(gesture_wise.items(), key=lambda kv: kv[1])[:5]
        most_difficult = [{"sign": s, "accuracy": a} for s, a in most_difficult]

        confidences = [a.confidence for a in attempts if a.confidence is not None]
        avg_confidence = round(sum(confidences) / len(confidences), 4) if confidences else None

        response_times = [a.time_taken_ms / 1000 for a in attempts if a.time_taken_ms is not None]
        avg_response_time = round(sum(response_times) / len(response_times), 3) if response_times else None

        chronological = sorted(attempts, key=lambda a: a.created_at)
        trend = self._bucketed_accuracy(chronological, num_buckets=5)

        return {
            "total_assessment_attempts": total,
            "correct_attempts": correct_count,
            "incorrect_attempts": incorrect_count,
            "overall_assessment_score_percent": overall_score,
            "gesture_wise_performance": gesture_wise,
            "most_difficult_gestures": most_difficult,
            "average_confidence": avg_confidence,
            "average_response_time_seconds": avg_response_time,
            "improvement_trend": trend,
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }

    @staticmethod
    def _bucketed_accuracy(chronological_attempts: list, num_buckets: int = 5) -> list[dict]:
        n = len(chronological_attempts)
        if n == 0:
            return []
        num_buckets = min(num_buckets, n)
        bucket_size = max(1, n // num_buckets)

        trend = []
        for i in range(0, n, bucket_size):
            bucket = chronological_attempts[i:i + bucket_size]
            if not bucket:
                continue
            correct = sum(1 for a in bucket if a.is_correct)
            trend.append({
                "attempts_range": f"{i + 1}-{i + len(bucket)}",
                "accuracy": round(correct / len(bucket), 4),
            })
        return trend

    @staticmethod
    def _compute_streak(attempts: list) -> int:
        """Counts consecutive days (ending today) with at least one attempt."""
        practice_dates = {a.created_at.date() for a in attempts}
        streak = 0
        day = datetime.now(timezone.utc).date()
        while day in practice_dates:
            streak += 1
            day -= timedelta(days=1)
        return streak
