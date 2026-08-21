"""
learning_path_service.py
---------------------------
Phases 14-16 (Sprint 2), now backed by PostgreSQL (Sprint 3) instead
of reports/attempts_log.json / reports/lesson_views.json.

Three distinct, deliberately separate concepts here (Phase 15/Sprint 2
calls this out explicitly - don't conflate them):

  1. Course progression (Phase 14) - deterministic status per lesson:
     not_started / in_progress / completed. Not a personalized
     recommendation engine - the same fixed A -> B -> ... -> Z order
     for everyone, computed from what's actually happened.

  2. Content completion (Phase 15) - "have they engaged with this
     lesson" (viewed it, or attempted practice on it). Deliberately
     easy to satisfy - not a measure of skill.

  3. Mastery foundation (Phase 16) - attempts/accuracy/confidence,
     explicitly not the final SRS weighted performance score.

Sprint 3: everything is now genuinely per-user (`user_id` scoped),
since PostgreSQL's `AssessmentRecord`/`LearnerLessonProgress` tables
require it - the single-tenant assumption Sprint 2 documented as a
JSON-file limitation is gone.
"""

from sqlalchemy.orm import Session

from app.content.course_service import CourseService
from app.repositories.assessment_repository import AssessmentRepository
from app.repositories.progress_repository import ProgressRepository

# Phase 16: simple, documented thresholds - not the final weighted scoring model.
_PROFICIENT_ACCURACY = 0.8
_PROFICIENT_MIN_ATTEMPTS = 3
_PRACTICING_ACCURACY = 0.5
_PRACTICING_MIN_ATTEMPTS = 2


class LearningPathService:
    def __init__(self, db: Session):
        self.db = db
        self.course_service = CourseService(db)
        self.assessment_repo = AssessmentRepository(db)
        self.progress_repo = ProgressRepository(db)

    # ---------------------------------------------------------------- #
    # Phase 15: content completion (viewing/engaging with a lesson)
    # ---------------------------------------------------------------- #

    def mark_lesson_viewed(self, user_id: str, lesson_id: int) -> None:
        self.progress_repo.mark_viewed(user_id, lesson_id)
        self.db.commit()

    # ---------------------------------------------------------------- #
    # Phase 16: mastery foundation
    # ---------------------------------------------------------------- #

    def get_mastery(self, user_id: str, lesson_id: int, attempts: list | None = None) -> dict:
        """
        Returns the Phase 16 mastery shape for one lesson. A lesson
        with zero attempts is "not_started" - never treated as "weak"
        (Phase 17: don't punish unattempted content).
        """
        if attempts is None:
            attempts = self.assessment_repo.list_for_lesson(user_id, lesson_id)

        num_attempts = len(attempts)
        if num_attempts == 0:
            return {
                "lesson_id": lesson_id, "attempts": 0, "correct_attempts": 0,
                "accuracy": None, "average_confidence": None, "best_score": None,
                "mastery_status": "not_started",
            }

        correct_attempts = sum(1 for a in attempts if a.is_correct)
        accuracy = round(correct_attempts / num_attempts, 4)
        confidences = [a.confidence for a in attempts if a.confidence is not None]
        average_confidence = round(sum(confidences) / len(confidences), 4) if confidences else None
        scores = [a.overall_score for a in attempts if a.overall_score is not None]
        best_score = round(max(scores), 4) if scores else None

        if accuracy >= _PROFICIENT_ACCURACY and num_attempts >= _PROFICIENT_MIN_ATTEMPTS:
            status = "proficient"
        elif accuracy >= _PRACTICING_ACCURACY and num_attempts >= _PRACTICING_MIN_ATTEMPTS:
            status = "practicing"
        else:
            status = "learning"

        return {
            "lesson_id": lesson_id, "attempts": num_attempts, "correct_attempts": correct_attempts,
            "accuracy": accuracy, "average_confidence": average_confidence, "best_score": best_score,
            "mastery_status": status,
        }

    # ---------------------------------------------------------------- #
    # Phase 14: deterministic course progression
    # ---------------------------------------------------------------- #

    def get_course_progress(self, user_id: str, course_id: str) -> dict:
        """
        For every lesson in the given course, in course order:
          - status: not_started | completed (see the in-progress note below)
          - mastery: the Phase 16 mastery dict
        """
        course = self.course_service.get_course(course_id)
        if course is None:
            return {"course_id": course_id, "lessons": [], "completed_count": 0, "total_count": 0}

        progress_rows = {p.lesson_id: p for p in self.progress_repo.get_all_for_user(user_id)}
        all_attempts = self.assessment_repo.list_all_for_user(user_id)
        attempts_by_lesson: dict[int, list] = {}
        for a in all_attempts:
            attempts_by_lesson.setdefault(a.lesson_id, []).append(a)

        lesson_ids: list[int] = []
        for module in course.modules:
            lesson_ids.extend(l.id for l in module.lessons)

        results = []
        completed_count = 0
        for lesson_id in lesson_ids:
            attempts = attempts_by_lesson.get(lesson_id, [])
            mastery = self.get_mastery(user_id, lesson_id, attempts)
            progress_row = progress_rows.get(lesson_id)
            is_viewed = progress_row is not None and progress_row.viewed_at is not None
            has_attempts = len(attempts) > 0

            # Phase 15: completion = engaged with the content at all
            # (viewed OR attempted) - never gated on a minimum score.
            completed = is_viewed or has_attempts
            status = "completed" if completed else "not_started"
            # Note: with this sprint's completion rule (any engagement =
            # completed), "in_progress" is not currently reachable - it's
            # a real status value in the interface for when a later
            # sprint tightens the completion rule.

            if completed:
                completed_count += 1

            results.append({"lesson_id": lesson_id, "status": status, "mastery": mastery})

        return {
            "course_id": course_id, "lessons": results,
            "completed_count": completed_count, "total_count": len(lesson_ids),
        }
