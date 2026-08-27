"""
AdminAnalyticsService -- aggregate, cross-user statistics for the Admin
Dashboard (Part 6 of the spec). Every number here is computed from real
`users` / `attempts` / `assessment_attempts` / `certificates` rows --
nothing is hardcoded, seeded, or simulated.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.assessment_entities import AssessmentAttempt
from app.models.attempt import Attempt
from app.models.certificate import Certificate
from app.models.user import ROLE_LEARNER, User


class AdminAnalyticsService:
    def get_overview(self, db: Session) -> dict:
        total_users = db.query(func.count(User.id)).filter(User.role == ROLE_LEARNER).scalar() or 0

        active_since = datetime.utcnow() - timedelta(days=7)
        active_user_ids = {
            row[0]
            for row in db.query(Attempt.user_id).filter(Attempt.created_at >= active_since).distinct()
        }
        active_user_ids |= {
            row[0]
            for row in db.query(AssessmentAttempt.user_id)
            .filter(AssessmentAttempt.started_at >= active_since)
            .distinct()
        }

        total_assessments = db.query(func.count(AssessmentAttempt.id)).scalar() or 0
        completed_assessments = (
            db.query(func.count(AssessmentAttempt.id))
            .filter(AssessmentAttempt.completed_at.isnot(None))
            .scalar()
            or 0
        )

        avg_practice_accuracy = self._avg_practice_accuracy(db)

        total_certificates = db.query(func.count(Certificate.id)).scalar() or 0

        return {
            "total_users": total_users,
            "active_users_last_7_days": len(active_user_ids),
            "total_assessments": total_assessments,
            "completed_assessments": completed_assessments,
            "average_accuracy": avg_practice_accuracy,
            "total_certificates_issued": total_certificates,
        }

    def get_user_performance(
        self, db: Session, search: Optional[str] = None, limit: int = 100
    ) -> List[dict]:
        query = db.query(User).filter(User.role == ROLE_LEARNER)
        if search:
            like = f"%{search.strip()}%"
            query = query.filter((User.full_name.ilike(like)) | (User.email.ilike(like)))
        users = query.order_by(User.created_at.desc()).limit(limit).all()

        results = []
        for user in users:
            practice_attempts = (
                db.query(Attempt).filter(Attempt.user_id == user.id).order_by(Attempt.created_at.asc()).all()
            )
            assessment_attempts = (
                db.query(AssessmentAttempt)
                .filter(AssessmentAttempt.user_id == user.id, AssessmentAttempt.completed_at.isnot(None))
                .all()
            )
            certificates_count = (
                db.query(func.count(Certificate.id)).filter(Certificate.user_id == user.id).scalar() or 0
            )

            accuracy = None
            avg_confidence = None
            if practice_attempts:
                correct = sum(1 for a in practice_attempts if a.is_correct)
                accuracy = round((correct / len(practice_attempts)) * 100, 1)
                confidences = [
                    a.stable_confidence if a.stable_confidence is not None else a.confidence
                    for a in practice_attempts
                ]
                avg_confidence = round(sum(confidences) / len(confidences), 3) if confidences else None

            results.append(
                {
                    "user_id": user.id,
                    "full_name": user.full_name,
                    "email": user.email,
                    "accuracy": accuracy,
                    "streak_days": self._current_streak_days(practice_attempts),
                    "total_practice_attempts": len(practice_attempts),
                    "assessment_attempts": len(assessment_attempts),
                    "average_confidence": avg_confidence,
                    "certificates_earned": certificates_count,
                    "joined_at": user.created_at.isoformat(),
                }
            )
        return results

    def get_charts(self, db: Session) -> dict:
        # Assessment pass/fail distribution
        completed = (
            db.query(AssessmentAttempt).filter(AssessmentAttempt.completed_at.isnot(None)).all()
        )
        passed = sum(1 for a in completed if a.passed)
        failed = len(completed) - passed

        # Certificates issued over time (by day, last 30 days present in data)
        certs = db.query(Certificate).order_by(Certificate.issued_at.asc()).all()
        certs_by_day: Dict[str, int] = defaultdict(int)
        for c in certs:
            certs_by_day[c.issued_at.strftime("%Y-%m-%d")] += 1

        # Learning streak leaderboard (top 5 by current streak)
        learners = db.query(User).filter(User.role == ROLE_LEARNER).all()
        streaks = []
        for user in learners:
            attempts = (
                db.query(Attempt).filter(Attempt.user_id == user.id).order_by(Attempt.created_at.asc()).all()
            )
            streak = self._current_streak_days(attempts)
            if streak > 0:
                streaks.append({"full_name": user.full_name, "streak_days": streak})
        streaks.sort(key=lambda s: s["streak_days"], reverse=True)

        return {
            "assessment_pass_fail": {"passed": passed, "failed": failed},
            "certificates_over_time": [
                {"date": day, "count": count} for day, count in sorted(certs_by_day.items())
            ],
            "top_streaks": streaks[:5],
        }

    # ------------------------------------------------------------------ #
    @staticmethod
    def _avg_practice_accuracy(db: Session) -> Optional[float]:
        total = db.query(func.count(Attempt.id)).scalar() or 0
        if total == 0:
            return None
        correct = db.query(func.count(Attempt.id)).filter(Attempt.is_correct.is_(True)).scalar() or 0
        return round((correct / total) * 100, 1)

    @staticmethod
    def _current_streak_days(attempts: List[Attempt]) -> int:
        if not attempts:
            return 0
        practiced_days = sorted({a.created_at.date() for a in attempts}, reverse=True)
        today = datetime.utcnow().date()
        if practiced_days[0] not in (today, today - timedelta(days=1)):
            return 0
        streak = 1
        for i in range(1, len(practiced_days)):
            if (practiced_days[i - 1] - practiced_days[i]).days == 1:
                streak += 1
            else:
                break
        return streak
