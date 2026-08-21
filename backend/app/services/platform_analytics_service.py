"""
platform_analytics_service.py
--------------------------------
Sprint 7 / Phase 22-23: platform-level aggregate analytics for the
Administrator dashboard - explicitly distinct from per-learner
analytics (AnalyticsService). Every number here is a real aggregate
query against PostgreSQL, never a fabricated/placeholder metric
(Phase 0's audit explicitly calls out "do not build on fake dashboard
data").

Phase 23's explicit requirement: aggregate "difficult signs" statistics
require a minimum sample count before being reported at all - a sign
with 1 attempt from 1 learner is not "the hardest sign on the
platform," it's noise.
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.models import AssessmentRecord, Course, PracticeSession, User, UserRole


class PlatformAnalyticsService:
    def __init__(self, db: Session):
        self.db = db

    def get_platform_overview(self) -> dict:
        role_counts = dict(
            self.db.execute(select(User.role, func.count(User.id)).group_by(User.role)).all()
        )
        role_counts = {r.value if hasattr(r, "value") else r: c for r, c in role_counts.items()}

        now = datetime.now(timezone.utc)
        active_since = now - timedelta(days=30)
        active_learner_ids = self.db.execute(
            select(func.count(func.distinct(AssessmentRecord.user_id)))
            .where(AssessmentRecord.created_at >= active_since)
        ).scalar_one()

        total_sessions = self.db.execute(select(func.count(PracticeSession.id))).scalar_one()
        total_accepted_assessments = self.db.execute(select(func.count(AssessmentRecord.id))).scalar_one()
        active_courses = self.db.execute(select(func.count(Course.id)).where(Course.is_active.is_(True))).scalar_one()

        recent_activity = self.db.execute(
            select(func.count(AssessmentRecord.id)).where(AssessmentRecord.created_at >= now - timedelta(days=7))
        ).scalar_one()

        # Platform-wide average gesture quality - a SYSTEM metric (how
        # well the assessment engine's inputs look on average across
        # everyone), kept explicitly separate from any individual
        # learner's performance score (Phase 14's "clearly distinguish
        # learner metrics from system metrics").
        avg_quality = self.db.execute(
            select(func.avg(AssessmentRecord.gesture_quality_score))
            .where(AssessmentRecord.gesture_quality_score.isnot(None))
        ).scalar_one()

        return {
            "total_users": sum(role_counts.values()),
            "users_by_role": {
                "learner": role_counts.get("learner", 0),
                "instructor": role_counts.get("instructor", 0),
                "accessibility_trainer": role_counts.get("accessibility_trainer", 0),
                "administrator": role_counts.get("administrator", 0),
            },
            "active_learners_30d": active_learner_ids,
            "active_courses": active_courses,
            "total_practice_sessions": total_sessions,
            "total_accepted_assessments": total_accepted_assessments,
            "recent_activity_7d": recent_activity,
            "average_platform_gesture_quality": round(avg_quality, 2) if avg_quality is not None else None,
        }

    def get_difficult_signs(self, min_samples: int = 5) -> list[dict]:
        """
        Phase 23: requires `min_samples` attempts (across ALL learners
        combined) before a sign is reported at all - never declares a
        sign "hardest" from one learner's one attempt.
        """
        counts_stmt = (
            select(
                AssessmentRecord.expected_gesture,
                func.count(AssessmentRecord.id).label("attempts"),
                func.avg(AssessmentRecord.gesture_quality_score).label("avg_quality"),
            )
            .group_by(AssessmentRecord.expected_gesture)
            .having(func.count(AssessmentRecord.id) >= min_samples)
            .order_by(func.avg(AssessmentRecord.gesture_quality_score).asc())
        )
        rows = self.db.execute(counts_stmt).all()

        results = []
        for row in rows:
            correct_count = self.db.execute(
                select(func.count(AssessmentRecord.id)).where(
                    AssessmentRecord.expected_gesture == row.expected_gesture,
                    AssessmentRecord.is_correct.is_(True),
                )
            ).scalar_one()
            results.append({
                "sign": row.expected_gesture, "sample_count": row.attempts,
                "average_gesture_quality": round(row.avg_quality, 2) if row.avg_quality is not None else None,
                "accuracy_rate": round(correct_count / row.attempts, 4),
            })
        return results
