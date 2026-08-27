"""
InstructorAnalyticsService -- dashboard overview for the Instructor role.

Per the Instructor Role spec, the dashboard shows: Total Courses, Total
Learners, Active Learners, Pending Assessments, Recent Learner Activity,
Course Performance Overview, Learner Progress Summary.

Scoping note: this platform doesn't (yet) have a formal learner<->
instructor enrollment system, so "Total Learners"/"Active Learners" are
platform-wide learner counts (same underlying numbers AdminAnalyticsService
exposes), not filtered to a specific instructor's roster. "Total Courses"
and "Course Performance Overview", however, ARE scoped to courses the
requesting instructor personally created. This is called out explicitly
in the changelog rather than silently pretending a roster feature exists.
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.assessment_entities import ASSESSMENT_STATUS_PUBLISHED, Assessment, AssessmentAttempt
from app.models.attempt import Attempt
from app.models.course_content import Course
from app.models.user import ROLE_LEARNER, User


class InstructorAnalyticsService:
    def get_overview(self, db: Session, instructor_id: str) -> dict:
        total_courses = db.query(func.count(Course.id)).filter(Course.created_by == instructor_id).scalar() or 0

        total_learners = db.query(func.count(User.id)).filter(User.role == ROLE_LEARNER).scalar() or 0

        active_since = datetime.utcnow() - timedelta(days=7)
        active_learner_ids = {
            row[0] for row in db.query(Attempt.user_id).filter(Attempt.created_at >= active_since).distinct()
        }

        # "Pending" = published assessments authored by this instructor
        # that have at least one started-but-not-completed attempt.
        my_assessment_ids = [
            row[0]
            for row in db.query(Assessment.id).filter(
                Assessment.created_by == instructor_id, Assessment.status == ASSESSMENT_STATUS_PUBLISHED
            )
        ]
        pending_assessments = 0
        if my_assessment_ids:
            pending_assessments = (
                db.query(func.count(AssessmentAttempt.id))
                .filter(
                    AssessmentAttempt.assessment_id.in_(my_assessment_ids),
                    AssessmentAttempt.completed_at.is_(None),
                )
                .scalar()
                or 0
            )

        return {
            "total_courses": total_courses,
            "total_learners": total_learners,
            "active_learners_last_7_days": len(active_learner_ids),
            "pending_assessments": pending_assessments,
        }

    def get_recent_learner_activity(self, db: Session, limit: int = 15) -> list:
        rows = db.query(Attempt).order_by(Attempt.created_at.desc()).limit(limit).all()
        return [
            {
                "learner_name": r.user.full_name if r.user else "Unknown",
                "expected_label": r.expected_label,
                "predicted_label": r.predicted_label,
                "is_correct": r.is_correct,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ]

    def get_course_performance(self, db: Session, instructor_id: str) -> list:
        """Structural overview of the instructor's own courses (lesson
        counts, publish status). No per-course completion/enrollment
        tracking exists yet, so this intentionally does not fabricate an
        accuracy/completion number tied to a specific course."""
        courses = (
            db.query(Course)
            .filter(Course.created_by == instructor_id)
            .order_by(Course.created_at.desc())
            .all()
        )
        return [
            {
                "course_id": c.id,
                "title": c.title,
                "status": c.status,
                "lesson_count": len(c.lessons),
                "created_at": c.created_at.isoformat(),
            }
            for c in courses
        ]

    def get_learner_progress_summary(self, db: Session) -> dict:
        total_attempts = db.query(func.count(Attempt.id)).scalar() or 0
        correct = db.query(func.count(Attempt.id)).filter(Attempt.is_correct.is_(True)).scalar() or 0
        average_accuracy = round((correct / total_attempts) * 100, 1) if total_attempts else None
        return {"total_practice_attempts": total_attempts, "average_accuracy": average_accuracy}
