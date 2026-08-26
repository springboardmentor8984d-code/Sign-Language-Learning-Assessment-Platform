"""
assessment_service.py

Manages the practice/assessment workflow sequence:

    User selects lesson -> Lesson displayed -> User clicks Practice ->
    Camera opens -> Landmarks extracted -> (placeholder response) ->
    Session ends

This service doesn't do any recognition itself - it orchestrates
SessionService (tracking the attempt) and GestureService (currently a
placeholder prediction). When the real classifier is ready, only
GestureService changes internally - this workflow stays the same.
"""

from typing import Optional

from app.content.lesson_service import LessonService
from app.services.session_service import SessionService
from app.services.gesture_service import GestureService


from app.ai.assessment.sign_accuracy_engine import SignAccuracyAssessmentEngine


class AssessmentService:
    def __init__(
        self,
        lesson_service: LessonService,
        session_service: SessionService,
        gesture_service: GestureService,
        assessment_engine: Optional[SignAccuracyAssessmentEngine] = None,
    ):
        self._lesson_service = lesson_service
        self._session_service = session_service
        self._gesture_service = gesture_service
        self._assessment_engine = assessment_engine

    def start_practice(self, lesson_id: int, student_id: str = "learner_001", auto_next: bool = True) -> Optional[dict]:
        """User selects lesson -> clicks Practice -> session starts."""
        lesson = self._lesson_service.get_lesson_by_id(lesson_id)
        if lesson is None:
            return None

        session = self._session_service.start_session(lesson_id, student_id, auto_next)
        return {"session": session, "lesson": lesson}

    def submit_attempt(
        self, 
        session_id: str, 
        image_bytes: Optional[bytes] = None, 
        student_id: Optional[str] = None,
        predicted_class: Optional[str] = None,
        correct: Optional[bool] = None,
        confidence: Optional[float] = None,
        inference_time_ms: Optional[float] = None,
    ) -> Optional[dict]:
        """Camera opens -> landmarks extracted -> prediction graded and recorded."""
        session = self._session_service.get_session(session_id)
        if session is None:
            return None

        actual_student_id = student_id or session.get("student_id") or "learner_001"
        current_lesson_id = session.get("current_lesson_id", session["lesson_id"])
        lesson = self._lesson_service.get_lesson_by_id(current_lesson_id)
        if lesson is None:
            return None
        expected_gesture = lesson["sign"].upper()

        # Run prediction or wrap input parameters
        from app.schemas.prediction import PredictionResponse
        if image_bytes is not None:
            prediction = self._gesture_service.predict(image_bytes)
            is_correct = (prediction.predicted_class.upper() == expected_gesture) if (prediction.success and prediction.predicted_class) else False
        else:
            is_correct = correct if correct is not None else False
            prediction = PredictionResponse(
                success=True,
                predicted_class=predicted_class,
                confidence=confidence if confidence is not None else 0.0,
                processing_time=(inference_time_ms / 1000.0) if inference_time_ms is not None else 0.0,
                landmarks=[0.5] * 63,
                probabilities={predicted_class: confidence} if (predicted_class and confidence is not None) else None,
                model_version="frontend",
                has_person=True,
                hand_count=1,
                upper_body_visible=True,
                partial_hand_visible=False,
                hand_centered=True,
            )

        if not prediction.success:
            session = self._session_service.record_attempt(session_id, correct=False)
            return {
                "session_id": session_id,
                "attempt_recorded": False,
                "attempt_number": session["attempts"],
                "session_accuracy": self._session_service.session_accuracy(session),
                "message": prediction.error or "No hand detected. Please try again.",
            }

        # Get motion records
        from app.services.motion_capture_service import get_motion_capture_manager
        motion_mgr = get_motion_capture_manager()
        motion_session = motion_mgr.get(session_id)
        motion_records = motion_session.records() if motion_session else None

        # Time taken and session accuracy
        time_taken = self._session_service.time_since_lesson_shown(session)
        session_accuracy = self._session_service.session_accuracy(session)

        # Assess using the accuracy engine
        engine = self._assessment_engine
        if engine is None:
            from app.services.progress_service import get_progress_service
            engine = SignAccuracyAssessmentEngine(get_progress_service())

        # Grade attempt (this records progress attempt in DB/JSON)
        record, feedback = engine.assess(
            student_id=actual_student_id,
            session_id=session_id,
            expected_gesture=expected_gesture,
            prediction=prediction,
            attempt_number=session["attempts"] + 1,
            time_taken_seconds=time_taken,
            session_accuracy=session_accuracy,
            motion_records=motion_records,
        )

        # Log attempt in practice session records
        session = self._session_service.record_attempt(session_id, correct=is_correct)

        # Spaced repetition curriculum advancement
        auto_advanced = False
        next_lesson = None
        alphabet_complete = False

        if is_correct and session.get("auto_next", True):
            # Dynamic RecommendationService construction to preserve test isolation
            from app.services.recommendation_service import RecommendationService
            from app.services.error_analysis_service import ErrorAnalysisService
            
            if engine is not None and hasattr(engine, "_progress_service"):
                prog_svc = engine._progress_service
                ea_svc = ErrorAnalysisService(prog_svc)
                rec_service = RecommendationService(prog_svc, ea_svc)
            else:
                from app.services.recommendation_service import get_recommendation_service
                rec_service = get_recommendation_service()

            recommendations = rec_service.get_recommendations(actual_student_id)
            
            next_sign = None
            if recommendations:
                next_sign = recommendations[0].alphabet.upper()

            if next_sign:
                from app.content.lesson_service import _LESSONS
                target_lesson = None
                for l in _LESSONS:
                    if l["sign"].upper() == next_sign:
                        target_lesson = l
                        break
                
                if target_lesson:
                    next_lesson = target_lesson
                    self._session_service.advance_lesson(session_id, target_lesson["id"])
                    auto_advanced = True

        if motion_session:
            motion_session.clear()

        return {
            "session_id": session_id,
            "attempt_recorded": True,
            "attempt_number": session["attempts"],
            "session_accuracy": self._session_service.session_accuracy(session),
            "message": feedback.message,
            "assessment": record.to_dict(),
            "feedback": feedback.to_dict(),
            "auto_advanced": auto_advanced,
            "next_lesson": next_lesson,
            "alphabet_complete": alphabet_complete,
        }

    def end_practice(self, session_id: str) -> Optional[dict]:
        """Session ends."""
        session = self._session_service.end_session(session_id)
        if session is None:
            return None
        duration = session["end_time"] - session["start_time"]
        accuracy = self._session_service.session_accuracy(session)
        return {
            "session": session,
            "duration_seconds": duration,
            "final_session_accuracy": accuracy,
import uuid
from datetime import datetime
from typing import List, Optional

# In-memory store for now
assessment_sessions = {}

ALPHABETS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")

class AssessmentService:

    def start_assessment(self, student_id: str, letter: str = None):
        """Start a new assessment session for a letter"""
        session_id = str(uuid.uuid4())
        target_letter = letter.upper() if letter else ALPHABETS[0]

        assessment_sessions[session_id] = {
            "session_id": session_id,
            "student_id": student_id,
            "target_letter": target_letter,
            "attempts": [],
            "correct": 0,
            "incorrect": 0,
            "total_attempts": 0,
            "session_accuracy": 0.0,
            "start_time": datetime.now().isoformat(),
            "status": "active"
        }

        return {
            "success": True,
            "message": f"Assessment started for letter {target_letter}",
            "data": {
                "session_id": session_id,
                "target_letter": target_letter,
                "instruction": f"Please perform the sign for letter '{target_letter}'"
            },
            "timestamp": datetime.now().isoformat()
        }

    def submit_attempt(self, session_id: str, predicted: str, confidence: float, inference_time: float):
        """Submit a prediction attempt and compare with target"""
        if session_id not in assessment_sessions:
            return {
                "success": False,
                "message": "Session not found",
                "data": None,
                "timestamp": datetime.now().isoformat()
            }

        session = assessment_sessions[session_id]
        target = session["target_letter"]
        is_correct = predicted.upper() == target.upper()

        attempt = {
            "attempt_number": session["total_attempts"] + 1,
            "target_letter": target,
            "predicted_letter": predicted,
            "is_correct": is_correct,
            "confidence": confidence,
            "inference_time_ms": inference_time,
            "timestamp": datetime.now().isoformat()
        }

        session["attempts"].append(attempt)
        session["total_attempts"] += 1

        if is_correct:
            session["correct"] += 1
        else:
            session["incorrect"] += 1

        session["session_accuracy"] = round(
            (session["correct"] / session["total_attempts"]) * 100, 2
        )

        return {
            "success": True,
            "message": "Attempt recorded",
            "data": {
                "result": "✓ Correct!" if is_correct else "✗ Incorrect",
                "is_correct": is_correct,
                "target_letter": target,
                "predicted_letter": predicted,
                "confidence": confidence,
                "attempt_number": session["total_attempts"],
                "session_accuracy": session["session_accuracy"],
                "correct": session["correct"],
                "incorrect": session["incorrect"]
            },
            "timestamp": datetime.now().isoformat()
        }

    def next_letter(self, session_id: str):
        """Move to next letter"""
        if session_id not in assessment_sessions:
            return {
                "success": False,
                "message": "Session not found",
                "data": None,
                "timestamp": datetime.now().isoformat()
            }

        session = assessment_sessions[session_id]
        current = session["target_letter"]
        current_idx = ALPHABETS.index(current.upper())
        next_idx = (current_idx + 1) % len(ALPHABETS)
        next_letter = ALPHABETS[next_idx]
        session["target_letter"] = next_letter

        return {
            "success": True,
            "message": f"Moving to letter {next_letter}",
            "data": {
                "session_id": session_id,
                "target_letter": next_letter,
                "instruction": f"Please perform the sign for letter '{next_letter}'"
            },
            "timestamp": datetime.now().isoformat()
        }

    def get_session_stats(self, session_id: str):
        """Get current session statistics"""
        if session_id not in assessment_sessions:
            return {
                "success": False,
                "message": "Session not found",
                "data": None,
                "timestamp": datetime.now().isoformat()
            }

        session = assessment_sessions[session_id]
        return {
            "success": True,
            "message": "Session stats fetched",
            "data": {
                "session_id": session_id,
                "target_letter": session["target_letter"],
                "total_attempts": session["total_attempts"],
                "correct": session["correct"],
                "incorrect": session["incorrect"],
                "session_accuracy": session["session_accuracy"],
                "start_time": session["start_time"]
            },
            "timestamp": datetime.now().isoformat()
        }