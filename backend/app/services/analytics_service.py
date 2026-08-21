"""
analytics_service.py
-----------------------
Sprint 6 / Phase 1: the Service layer between the API routers and the
pure `app/analytics/*` engine modules. All PostgreSQL access for
analytics happens here (via existing Sprint 3 repositories - nothing
new added except read methods that were already generic enough to
reuse) - the analytics modules themselves never import SQLAlchemy.

Phase 25: every method takes an explicit `user_id` parameter (never
"current user" implicitly) specifically so the exact same methods work
for a learner's own analytics AND for an authorized
instructor/trainer/admin looking at one learner's analytics - the
router layer is what enforces WHO is allowed to call this with WHICH
user_id (see api/analytics.py, api/staff.py), not this service.

Phase 32 (performance): every method here does ONE bulk fetch per data
source (all attempts, all lesson-progress rows, all courses) and then
computes everything in Python on that in-memory set - consistent with
Sprint 3's existing ProgressService precedent, and nowhere near the
high-frequency live-frame/predict hot path (verified: nothing in
app/ai/ml/inference/realtime_pipeline.py or the /practice/*/live-frame
route imports this module at all).
"""

from sqlalchemy.orm import Session

from app.analytics import constants as C
from app.analytics.confusion import compute_confusion_matrix
from app.analytics.consistency import compute_consistency
from app.analytics.error_patterns import compute_error_patterns
from app.analytics.improvement import compute_improvement
from app.analytics.learning_velocity import compute_velocity
from app.analytics.mastery import compute_sign_mastery, next_review_at
from app.analytics.performance_score import compute_performance_score
from app.analytics.progress_trends import compute_trend
from app.analytics.recommendation_engine import build_recommendations
from app.analytics.sign_metrics import compute_all_sign_metrics, strongest_and_weakest
from app.content.course_service import CourseService
from app.repositories.assessment_repository import AssessmentRepository
from app.repositories.progress_repository import ProgressRepository
from app.services.learning_path_service import LearningPathService


class AnalyticsService:
    def __init__(self, db: Session):
        self.db = db
        self.assessment_repo = AssessmentRepository(db)
        self.progress_repo = ProgressRepository(db)
        self.course_service = CourseService(db)
        self.learning_path_service = LearningPathService(db)

    # ------------------------------------------------------------------
    # Shared data loading (Phase 32: one bulk fetch, reused across metrics)
    # ------------------------------------------------------------------

    def _load(self, user_id: str):
        attempts = self.assessment_repo.list_all_for_user(user_id)
        lesson_progress_rows = self.progress_repo.get_all_for_user(user_id)
        # Deliberately CourseRepository.list_lessons() (full ORM Lesson
        # rows), NOT CourseService.get_all_lessons() - the latter returns
        # the trimmed LessonSummary schema, which has no
        # `practice_enabled` field. The recommendation engine's
        # _is_practiceable() needs the real column.
        all_lessons = self.course_service.repo.list_lessons()
        lessons_by_sign = {l.sign: l for l in all_lessons}
        lessons_by_id = {l.id: l for l in all_lessons}
        all_signs = {l.sign for l in all_lessons}
        return attempts, lesson_progress_rows, lessons_by_sign, lessons_by_id, all_signs

    def _all_course_progress(self, user_id: str) -> list[dict]:
        courses = self.course_service.get_courses()
        return [self.learning_path_service.get_course_progress(user_id, c.id) for c in courses]

    def _primary_course_progress(self, user_id: str) -> dict:
        """The learning-path source for CONTINUE_LEARNING_PATH
        recommendations - the flagship A-Z course. Falls back to the
        first available course if that ID is ever missing (e.g. a
        differently-seeded environment), rather than crashing."""
        from app.content.course_service import ALPHABET_COURSE_ID

        if self.course_service.get_course(ALPHABET_COURSE_ID) is not None:
            return self.learning_path_service.get_course_progress(user_id, ALPHABET_COURSE_ID)

        courses = self.course_service.get_courses()
        if not courses:
            return {"course_id": None, "lessons": [], "completed_count": 0, "total_count": 0}
        return self.learning_path_service.get_course_progress(user_id, courses[0].id)

    # ------------------------------------------------------------------
    # Phase 3-4: per-sign
    # ------------------------------------------------------------------

    def get_sign_metrics(self, user_id: str) -> dict:
        attempts, _, lessons_by_sign, _, all_signs = self._load(user_id)
        metrics = compute_all_sign_metrics(attempts, all_signs)
        strongest, weakest = strongest_and_weakest(metrics)
        return {
            "signs": metrics, "strongest_signs": strongest, "weakest_signs": weakest,
            "analytics_engine_version": C.ANALYTICS_ENGINE_VERSION,
        }

    # ------------------------------------------------------------------
    # Phase 5-6: errors / confusions
    # ------------------------------------------------------------------

    def get_error_patterns(self, user_id: str) -> dict:
        attempts, *_ = self._load(user_id)
        return {"error_patterns": compute_error_patterns(attempts), "analytics_engine_version": C.ANALYTICS_ENGINE_VERSION}

    def get_confusions(self, user_id: str) -> dict:
        attempts, *_ = self._load(user_id)
        return {"confusions": compute_confusion_matrix(attempts), "analytics_engine_version": C.ANALYTICS_ENGINE_VERSION}

    # ------------------------------------------------------------------
    # Phase 7: trend
    # ------------------------------------------------------------------

    def get_trend(self, user_id: str, window: str = "30d") -> dict:
        attempts, *_ = self._load(user_id)
        return {**compute_trend(attempts, window=window), "analytics_engine_version": C.ANALYTICS_ENGINE_VERSION}

    # ------------------------------------------------------------------
    # Phase 8: learning velocity
    # ------------------------------------------------------------------

    def get_learning_velocity(self, user_id: str) -> dict:
        attempts, lesson_progress_rows, *_ = self._load(user_id)
        return {**compute_velocity(attempts, lesson_progress_rows), "analytics_engine_version": C.ANALYTICS_ENGINE_VERSION}

    # ------------------------------------------------------------------
    # Phase 14: performance score
    # ------------------------------------------------------------------

    def get_performance_score(self, user_id: str) -> dict:
        attempts, *_ = self._load(user_id)
        course_progress_summaries = self._all_course_progress(user_id)
        return compute_performance_score(attempts=attempts, course_progress_summaries=course_progress_summaries)

    # ------------------------------------------------------------------
    # Phase 21-22: mastery + spaced review, per sign
    # ------------------------------------------------------------------

    def get_mastery_overview(self, user_id: str) -> dict:
        attempts, _, lessons_by_sign, _, all_signs = self._load(user_id)
        by_sign = {}
        for a in attempts:
            by_sign.setdefault(a.expected_gesture, []).append(a)

        result = {}
        for sign in all_signs:
            mastery = compute_sign_mastery(by_sign.get(sign, []))
            last_practiced = None
            if by_sign.get(sign):
                last_practiced = max(a.created_at for a in by_sign[sign])
            result[sign] = {**mastery, "next_review_at": next_review_at(mastery["mastery_state"], last_practiced)}
        return {"mastery": result, "analytics_engine_version": C.ANALYTICS_ENGINE_VERSION}

    def _sign_mastery_map(self, attempts: list, all_signs: set) -> dict:
        by_sign = {}
        for a in attempts:
            by_sign.setdefault(a.expected_gesture, []).append(a)
        return {sign: compute_sign_mastery(by_sign.get(sign, [])) for sign in all_signs}

    # ------------------------------------------------------------------
    # Phase 23: overview (consolidated, avoids redundant endpoints)
    # ------------------------------------------------------------------

    def get_overview(self, user_id: str) -> dict:
        attempts, lesson_progress_rows, lessons_by_sign, lessons_by_id, all_signs = self._load(user_id)
        course_progress_summaries = self._all_course_progress(user_id)

        performance = compute_performance_score(attempts=attempts, course_progress_summaries=course_progress_summaries)
        trend_30d = compute_trend(attempts, window="30d")
        velocity = compute_velocity(attempts, lesson_progress_rows)
        consistency = compute_consistency(attempts)
        sign_metrics = compute_all_sign_metrics(attempts, all_signs)
        strongest, weakest = strongest_and_weakest(sign_metrics, limit=5)
        error_patterns = compute_error_patterns(attempts, top_n=3)

        return {
            "performance_score": performance,
            "trend_30d": trend_30d,
            "learning_velocity": velocity,
            "practice_consistency": consistency,
            "strongest_signs": strongest,
            "weakest_signs": weakest,
            "top_error_patterns": error_patterns,
            "total_meaningful_attempts": performance["meaningful_attempts"],
            "analytics_engine_version": C.ANALYTICS_ENGINE_VERSION,
        }

    # ------------------------------------------------------------------
    # Phase 16-20: recommendations
    # ------------------------------------------------------------------

    def get_recommendations(self, user_id: str) -> dict:
        attempts, lesson_progress_rows, lessons_by_sign, lessons_by_id, all_signs = self._load(user_id)
        sign_metrics = compute_all_sign_metrics(attempts, all_signs)
        sign_mastery = self._sign_mastery_map(attempts, all_signs)
        confusion_pairs = compute_confusion_matrix(attempts, top_n=20)
        primary_course_progress = self._primary_course_progress(user_id)

        return build_recommendations(
            attempts=attempts, sign_metrics=sign_metrics, sign_mastery=sign_mastery,
            confusion_pairs=confusion_pairs, lessons_by_sign=lessons_by_sign, lessons_by_id=lessons_by_id,
            lesson_progress_rows=lesson_progress_rows, primary_course_progress=primary_course_progress,
        )

    # ------------------------------------------------------------------
    # Phase 25: instructor/trainer service foundation - same methods,
    # explicit user_id, no new logic needed. Named for discoverability
    # by future dashboard work; they are NOT new endpoints themselves.
    # ------------------------------------------------------------------

    def get_learner_overview(self, user_id: str) -> dict:
        return self.get_overview(user_id)

    def get_learner_error_patterns(self, user_id: str) -> dict:
        return self.get_error_patterns(user_id)

    def get_learner_recommendations(self, user_id: str) -> dict:
        return self.get_recommendations(user_id)

    # ------------------------------------------------------------------
    # Sprint 7 / Phase 6: needs-attention - built from data every method
    # above already computes, no new formula, no duplicated query.
    # ------------------------------------------------------------------

    def get_needs_attention(self, user_id: str) -> dict:
        from datetime import datetime, timezone

        from app.analytics.needs_attention import compute_needs_attention

        attempts, _, _, _, all_signs = self._load(user_id)
        sign_metrics = compute_all_sign_metrics(attempts, all_signs)
        trend_30d = compute_trend(attempts, window="30d")
        consistency = compute_consistency(attempts)
        error_patterns = compute_error_patterns(attempts)
        confusions = compute_confusion_matrix(attempts)

        meaningful = [a for a in attempts if a.assessment_state is None or
                      a.assessment_state in C.MEANINGFUL_ASSESSMENT_STATES]
        days_since_last_practice = None
        if meaningful:
            last = max(a.created_at for a in meaningful)
            days_since_last_practice = (datetime.now(timezone.utc) - last).days

        return compute_needs_attention(
            sign_metrics=sign_metrics, trend_30d=trend_30d, consistency=consistency,
            error_patterns=error_patterns, confusions=confusions,
            days_since_last_practice=days_since_last_practice,
        )
