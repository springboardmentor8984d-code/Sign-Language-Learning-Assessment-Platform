"""
assessment_service.py
-----------------------
Sign Accuracy Assessment Engine.

Sprint 5: gesture-quality scoring, deviation detection, and feedback
generation now go through app/ai/assessment/assessment_engine.py
(geometry-based, backed by real reference profiles) instead of the
old feedback_engine.py rule list + confidence-as-quality shortcut.
See docs/assessment_engine_audit.md for exactly what changed and why,
and docs/sign_accuracy_assessment.md for the full new scoring design.

Backward compatibility (important): every field AttemptResponse
already had before Sprint 5 keeps its exact old meaning and scale
(e.g. `overall_assessment_score` stays 0-1, since the frontend already
does `* 100` on it) - Sprint 5's richer, 0-100-scale data
(gesture_quality_score, component_scores, etc.) is exposed under NEW
field names, never by repurposing an old one. See
app/schemas/attempt.py's comment for the same note.

Sprint 3's transaction design (AssessmentRecord insert +
LearnerLessonProgress touch, committed together or not at all) is
unchanged - only what's written to the (now wider) AssessmentRecord
row changed.
"""

import logging

from app.ai.assessment import assessment_engine, gesture_analyzer, reference_profiles
from app.ai.ml.inference import realtime_pipeline
from app.content.course_service import CourseService
from app.content.lesson_service import LessonService
from app.core.config import settings
from app.repositories.assessment_repository import AssessmentRepository
from app.repositories.progress_repository import ProgressRepository
from app.schemas.attempt import AttemptResponse
from app.schemas.session import SessionResponse
from app.services.gesture_service import GestureService
from app.services.progress_service import ProgressService
from app.services.session_service import SessionService

logger = logging.getLogger(__name__)


class AssessmentService:
    def __init__(self, db, session_service: SessionService, gesture_service: GestureService,
                 lesson_service: LessonService, progress_service: ProgressService | None = None):
        self.db = db
        self.session_service = session_service
        self.gesture_service = gesture_service
        self.lesson_service = lesson_service
        self.progress_service = progress_service or ProgressService(db)
        self.assessment_repo = AssessmentRepository(db)
        self.progress_repo = ProgressRepository(db)
        self.course_service = CourseService(db)

    def start_practice(self, user_id: str, lesson_id: int) -> SessionResponse:
        return self.session_service.start_session(user_id, lesson_id)

    def submit_attempt(self, session_id: str, user_id: str, image_bytes: bytes | None) -> AttemptResponse:
        session = self.session_service.get_session(session_id)
        lesson = self.lesson_service.get_lesson_by_id(session.lesson_id)
        expected_sign = lesson.sign if lesson else "?"

        # --- Gesture Comparison (unchanged - Sprint 1's classifier, untouched) ---
        prediction = self.gesture_service.predict(image_bytes)
        predicted_sign = prediction.gesture

        # --- Accuracy Score Calculation ---
        correct = bool(predicted_sign) and predicted_sign.strip().lower() == expected_sign.strip().lower()
        _, time_taken_seconds = self.session_service.record_attempt(session_id, correct)

        # --- Stability stats from the real-time pipeline (in-memory only - Phase 13/30) ---
        rt_session = realtime_pipeline.get_session(session_id)
        unstable_frames = rt_session.unstable_frame_count if rt_session else 0
        stability_score_0_1 = rt_session.get_stability_score() if rt_session else 1.0

        # --- Sprint 5: Sign Accuracy Assessment + Explainable Feedback Engine ---
        landmarks = getattr(prediction, "landmarks", None)
        result = assessment_engine.assess(
            expected_sign=expected_sign, predicted_sign=predicted_sign,
            classification_confidence=prediction.confidence, landmarks=landmarks,
            frame_status="ok",  # NoHandDetectedError already short-circuited before this point - see the engine's docstring
            stability_score_0_1=stability_score_0_1, model_version=prediction.model_version,
            confidence_threshold=settings.CONFIDENCE_THRESHOLD,
        )

        feedback_messages = [m for m in [result.feedback.primary] + result.feedback.secondary if m]

        debug_info = None
        if settings.ASSESSMENT_DEBUG:
            thresholds = reference_profiles.get_state_thresholds() or gesture_analyzer.DEFAULT_STATE_THRESHOLDS
            debug_info = {
                "geometric_features": gesture_analyzer.compute_geometric_features(landmarks) if landmarks else None,
                "finger_states": gesture_analyzer.get_finger_states(landmarks, thresholds) if landmarks else None,
                "hand_orientation": gesture_analyzer.hand_orientation(landmarks) if landmarks else None,
                "state_thresholds_used": thresholds,
            }

        # --- Transaction (Sprint 3 Phase 12, unchanged boundary): AssessmentRecord
        # insert + progress touch, committed together or not at all. ---
        try:
            self.assessment_repo.create(
                session_id=session_id, user_id=user_id, lesson_id=session.lesson_id,
                expected_gesture=expected_sign, predicted_gesture=predicted_sign, is_correct=correct,
                confidence=prediction.confidence, inference_time_ms=round(prediction.processing_time * 1000, 3),
                time_taken_ms=round(time_taken_seconds * 1000, 3), stability_score=stability_score_0_1,
                unstable_frame_count=unstable_frames, overall_score=result.overall_assessment_score / 100,
                feedback=feedback_messages,
                gesture_quality_score=result.gesture_quality_score, assessment_state=result.state,
                primary_feedback=result.feedback.primary,
                component_scores=result.component_scores.model_dump(),
                detected_issues=[i.model_dump() for i in result.detected_issues],
                model_version=result.model_version, reference_profile_version=result.reference_profile_version,
                assessment_engine_version=result.assessment_engine_version,
            )
            self.progress_repo.mark_practiced(user_id, session.lesson_id)
            self.db.commit()
        except Exception:
            self.db.rollback()
            logger.exception("Assessment submission transaction failed for session_id=%s - rolled back.", session_id)
            raise

        overall_gesture_accuracy = self.progress_service.get_sign_accuracy(user_id, expected_sign)
        session_accuracy = self.session_service.get_session_accuracy(session_id)
        session_attempts = self.session_service.practice_repo.count_attempts(session_id)

        # --- Phase 13 (Sprint 2, unchanged) Auto Next: only ever offer a next
        # lesson after a genuinely correct, accepted assessment. ---
        next_lesson_id = None
        if correct:
            next_lesson = self.course_service.get_next_lesson(session.lesson_id)
            next_lesson_id = next_lesson.id if next_lesson else None

        if rt_session:
            rt_session.unstable_frame_count = 0
            rt_session.prediction_window.clear()

        return AttemptResponse(
            expected_sign=expected_sign,
            predicted_sign=predicted_sign,
            correct=correct,
            confidence=prediction.confidence,
            overall_gesture_accuracy=overall_gesture_accuracy,
            session_accuracy=session_accuracy,
            session_attempts=session_attempts,
            time_taken_seconds=time_taken_seconds,
            unstable_frames=unstable_frames,
            gesture_stability_score=stability_score_0_1,
            overall_assessment_score=result.overall_assessment_score / 100,  # legacy field stays 0-1
            feedback=feedback_messages,
            next_lesson_id=next_lesson_id,
            classification_confidence=result.classification_confidence,
            gesture_quality_score=result.gesture_quality_score,
            assessment_state=result.state,
            primary_feedback=result.feedback.primary,
            secondary_feedback=result.feedback.secondary,
            component_scores=result.component_scores.model_dump(),
            detected_issues=[i.model_dump() for i in result.detected_issues],
            model_version=result.model_version,
            reference_profile_version=result.reference_profile_version,
            assessment_engine_version=result.assessment_engine_version,
            debug=debug_info,
        )

    def end_practice(self, session_id: str) -> SessionResponse:
        return self.session_service.end_session(session_id)
