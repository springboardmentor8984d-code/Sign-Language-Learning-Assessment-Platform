"""
TrainerAnalyticsService -- dashboard + learner-profile views for the
Accessibility Trainer role.

Per the Accessibility Trainer Role spec, the dashboard shows: Total
Assigned Learners, Active Learners, Learners Needing Attention, Average
Skill Progress, Practice Activity, Weak Skill Areas, Recent Assessment
Results, Learner Improvement Trends.

Scoping note (same as InstructorAnalyticsService): no formal learner<->
trainer assignment system exists yet, so "Assigned Learners" means every
learner on the platform. Called out explicitly rather than silently
faking a roster feature.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timedelta
from typing import List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.assessment_entities import AssessmentAttempt
from app.models.attempt import Attempt
from app.models.trainer_note import TrainerNote
from app.models.user import ROLE_LEARNER, User

NEEDS_ATTENTION_ACCURACY_THRESHOLD = 60.0  # percent


class LearnerNotFoundError(Exception):
    pass


class TrainerAnalyticsService:
    def get_overview(self, db: Session) -> dict:
        learners = db.query(User).filter(User.role == ROLE_LEARNER).all()
        total_learners = len(learners)

        active_since = datetime.utcnow() - timedelta(days=7)
        active_learner_ids = {
            row[0] for row in db.query(Attempt.user_id).filter(Attempt.created_at >= active_since).distinct()
        }

        needs_attention = 0
        accuracies = []
        for learner in learners:
            attempts = db.query(Attempt).filter(Attempt.user_id == learner.id).all()
            if not attempts:
                continue
            correct = sum(1 for a in attempts if a.is_correct)
            accuracy = (correct / len(attempts)) * 100
            accuracies.append(accuracy)
            if accuracy < NEEDS_ATTENTION_ACCURACY_THRESHOLD:
                needs_attention += 1

        average_skill_progress = round(sum(accuracies) / len(accuracies), 1) if accuracies else None

        recent_since = datetime.utcnow() - timedelta(days=1)
        practice_activity_today = (
            db.query(func.count(Attempt.id)).filter(Attempt.created_at >= recent_since).scalar() or 0
        )

        return {
            "total_assigned_learners": total_learners,
            "active_learners_last_7_days": len(active_learner_ids),
            "learners_needing_attention": needs_attention,
            "average_skill_progress": average_skill_progress,
            "practice_activity_today": practice_activity_today,
        }

    def get_weak_skill_areas(self, db: Session, top_n: int = 5) -> list:
        """Most-difficult letters aggregated ACROSS ALL learners -- a
        platform-wide "what's hard for everyone" view, distinct from any
        one learner's personal weak-gesture list (RecommendationService)."""
        rows = db.query(Attempt.expected_label, Attempt.is_correct).all()
        buckets: dict = defaultdict(lambda: {"attempts": 0, "correct": 0})
        for label, is_correct in rows:
            buckets[label]["attempts"] += 1
            if is_correct:
                buckets[label]["correct"] += 1

        results = [
            {
                "label": label,
                "attempts": counts["attempts"],
                "accuracy": round((counts["correct"] / counts["attempts"]) * 100, 1) if counts["attempts"] else 0.0,
            }
            for label, counts in buckets.items()
            if counts["attempts"] >= 3  # ignore near-zero-sample noise
        ]
        results.sort(key=lambda r: r["accuracy"])
        return results[:top_n]

    def get_recent_assessment_results(self, db: Session, limit: int = 10) -> list:
        rows = (
            db.query(AssessmentAttempt)
            .filter(AssessmentAttempt.completed_at.isnot(None))
            .order_by(AssessmentAttempt.completed_at.desc())
            .limit(limit)
            .all()
        )
        return [
            {
                "learner_name": r.user.full_name if r.user else "Unknown",
                "assessment_title": r.assessment.title if r.assessment else "Unknown",
                "score": r.score,
                "passed": r.passed,
                "completed_at": r.completed_at.isoformat(),
            }
            for r in rows
        ]

    def get_improvement_trends(self, db: Session, top_n: int = 5) -> dict:
        """Splits each learner's attempt history in half chronologically
        and compares accuracy -- the same "recent decline" signal
        RecommendationService uses per-gesture, aggregated per-learner
        here instead."""
        learners = db.query(User).filter(User.role == ROLE_LEARNER).all()
        trends = []
        for learner in learners:
            attempts = (
                db.query(Attempt)
                .filter(Attempt.user_id == learner.id)
                .order_by(Attempt.created_at.asc())
                .all()
            )
            if len(attempts) < 4:
                continue
            mid = len(attempts) // 2
            earlier, recent = attempts[:mid], attempts[mid:]
            earlier_acc = sum(1 for a in earlier if a.is_correct) / len(earlier) * 100
            recent_acc = sum(1 for a in recent if a.is_correct) / len(recent) * 100
            trends.append(
                {
                    "learner_id": learner.id,
                    "learner_name": learner.full_name,
                    "earlier_accuracy": round(earlier_acc, 1),
                    "recent_accuracy": round(recent_acc, 1),
                    "change": round(recent_acc - earlier_acc, 1),
                }
            )
        improving = sorted([t for t in trends if t["change"] > 0], key=lambda t: t["change"], reverse=True)
        declining = sorted([t for t in trends if t["change"] < 0], key=lambda t: t["change"])
        return {"improving": improving[:top_n], "declining": declining[:top_n]}

    # ------------------------------------------------------------------ #
    # Individual learner profile (spec: "Open individual learner profile")
    # ------------------------------------------------------------------ #
    def get_learner_profile(self, db: Session, learner_id: str) -> dict:
        learner = db.query(User).filter(User.id == learner_id, User.role == ROLE_LEARNER).first()
        if learner is None:
            raise LearnerNotFoundError(f"Learner not found: {learner_id}")

        attempts = (
            db.query(Attempt).filter(Attempt.user_id == learner_id).order_by(Attempt.created_at.desc()).all()
        )
        total = len(attempts)
        correct = sum(1 for a in attempts if a.is_correct)
        accuracy = round((correct / total) * 100, 1) if total else None

        per_letter: dict = defaultdict(lambda: {"attempts": 0, "correct": 0})
        for a in attempts:
            per_letter[a.expected_label]["attempts"] += 1
            if a.is_correct:
                per_letter[a.expected_label]["correct"] += 1
        weak_signs = sorted(
            [
                {
                    "label": label,
                    "attempts": c["attempts"],
                    "accuracy": round((c["correct"] / c["attempts"]) * 100, 1),
                }
                for label, c in per_letter.items()
            ],
            key=lambda r: r["accuracy"],
        )[:5]

        assessment_attempts = (
            db.query(AssessmentAttempt)
            .filter(AssessmentAttempt.user_id == learner_id, AssessmentAttempt.completed_at.isnot(None))
            .order_by(AssessmentAttempt.completed_at.desc())
            .limit(10)
            .all()
        )

        return {
            "learner_id": learner.id,
            "full_name": learner.full_name,
            "email": learner.email,
            "joined_at": learner.created_at.isoformat(),
            "total_practice_attempts": total,
            "overall_accuracy": accuracy,
            "recent_practice": [
                {
                    "expected_label": a.expected_label,
                    "predicted_label": a.predicted_label,
                    "is_correct": a.is_correct,
                    "confidence": a.stable_confidence if a.stable_confidence is not None else a.confidence,
                    "created_at": a.created_at.isoformat(),
                }
                for a in attempts[:20]
            ],
            "weak_signs": weak_signs,
            "assessment_history": [
                {
                    "assessment_title": a.assessment.title if a.assessment else "Unknown",
                    "score": a.score,
                    "passed": a.passed,
                    "completed_at": a.completed_at.isoformat(),
                }
                for a in assessment_attempts
            ],
        }


class TrainerNoteService:
    def add_note(self, db: Session, learner_id: str, author, message: str) -> TrainerNote:
        note = TrainerNote(
            learner_id=learner_id, author_id=author.id, author_name=author.full_name, message=message.strip()
        )
        db.add(note)
        db.commit()
        db.refresh(note)
        return note

    def list_notes(self, db: Session, learner_id: str) -> List[TrainerNote]:
        return (
            db.query(TrainerNote)
            .filter(TrainerNote.learner_id == learner_id)
            .order_by(TrainerNote.created_at.desc())
            .all()
        )
