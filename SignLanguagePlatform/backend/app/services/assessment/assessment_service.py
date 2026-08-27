"""
AssessmentEngine -- turns a raw prediction into a scored, persisted attempt.

Flow (matches the required architecture exactly):

    Expected Letter
        |
    Prediction
        |
    Correct / Incorrect
        |
    Confidence
        |
    Gesture Accuracy
        |
    Session Accuracy
        |
    Attempt Counter
        |
    Assessment Record (persisted)
"""

from __future__ import annotations

import json
import logging
from typing import List, Optional, Sequence

from sqlalchemy.orm import Session

from app.models.attempt import Attempt
from app.models.practice_session import PracticeSession
from app.services.feedback.feedback_engine import FeedbackEngine
from app.services.feedback.realtime_rules import PipelineFeedbackState
from app.services.prediction.engine import PredictionEngine
from app.services.realtime.assessment_scoring import score_breakdown
from app.services.realtime.stability_scoring import compute_gesture_stability_score

logger = logging.getLogger("asl_pipeline.assessment")


class AssessmentEngine:
    def __init__(self, prediction_engine: PredictionEngine, feedback_engine: Optional[FeedbackEngine] = None):
        self.prediction_engine = prediction_engine
        self.feedback_engine = feedback_engine or FeedbackEngine()

    # ------------------------------------------------------------------ #
    # Practice sessions
    # ------------------------------------------------------------------ #
    def start_session(self, db: Session, user_id: str, unit: str = "alphabet") -> PracticeSession:
        session = PracticeSession(user_id=user_id, unit=unit)
        db.add(session)
        db.commit()
        db.refresh(session)
        return session

    def end_session(self, db: Session, session_id: str, user_id: str) -> Optional[PracticeSession]:
        session = (
            db.query(PracticeSession)
            .filter(PracticeSession.id == session_id, PracticeSession.user_id == user_id)
            .first()
        )
        if session is None:
            return None
        from datetime import datetime

        session.ended_at = datetime.utcnow()
        db.commit()
        db.refresh(session)
        return session

    # ------------------------------------------------------------------ #
    # Attempts
    # ------------------------------------------------------------------ #
    def score_attempt(
        self,
        db: Session,
        user_id: str,
        expected_label: str,
        landmarks: Optional[Sequence[Sequence[float]]] = None,
        image_base64: Optional[str] = None,
        hand_label: str = "Right",
        session_id: Optional[str] = None,
    ) -> dict:
        result = self.prediction_engine.predict(
            landmarks=landmarks, image_base64=image_base64, hand_label=hand_label
        )

        expected_norm = expected_label.strip().upper()
        predicted_norm = result.top_label.strip().upper()
        is_correct = result.landmarks_valid and expected_norm == predicted_norm
        gesture_accuracy = result.top_confidence if is_correct else 0.0

        attempt = Attempt(
            user_id=user_id,
            session_id=session_id,
            expected_label=expected_norm,
            predicted_label=predicted_norm,
            confidence=result.top_confidence,
            inference_time=result.processing_time,
            is_correct=is_correct,
        )
        db.add(attempt)

        session_accuracy = None
        session_attempt_count = None
        if session_id:
            session = (
                db.query(PracticeSession)
                .filter(PracticeSession.id == session_id, PracticeSession.user_id == user_id)
                .first()
            )
            if session is not None:
                session.total_attempts += 1
                if is_correct:
                    session.correct_attempts += 1
                session_accuracy = (
                    session.correct_attempts / session.total_attempts if session.total_attempts else 0.0
                )
                session_attempt_count = session.total_attempts

        db.commit()
        db.refresh(attempt)

        feedback_messages: List[str] = self.feedback_engine.evaluate(
            expected_label=expected_norm,
            predicted_label=predicted_norm,
            confidence=result.top_confidence,
            landmarks=landmarks,
        )

        return {
            "attempt_id": attempt.id,
            "expected_label": expected_norm,
            "predicted_label": predicted_norm,
            "confidence": result.top_confidence,
            "is_correct": is_correct,
            "inference_time": result.processing_time,
            "gesture_accuracy": gesture_accuracy,
            "session_accuracy": session_accuracy if session_accuracy is not None else (1.0 if is_correct else 0.0),
            "session_attempt_count": session_attempt_count if session_attempt_count is not None else 1,
            "feedback": feedback_messages,
        }

    # ------------------------------------------------------------------ #
    # Real-time stable-gesture attempts (additive -- score_attempt() above
    # is completely untouched and remains the manual "Check" flow's path).
    # ------------------------------------------------------------------ #
    def score_stable_attempt(
        self,
        db: Session,
        user_id: str,
        expected_label: str,
        predicted_label: str,
        stable_confidence: float,
        inference_time: float,
        completion_time_seconds: Optional[float],
        unstable_frame_count: int,
        invalid_frame_count: int,
        landmark_sequence: Optional[Sequence[Sequence[float]]] = None,
        expected_label_probability: Optional[float] = None,
        session_id: Optional[str] = None,
        validation_facts: Optional[dict] = None,
    ) -> dict:
        """
        Persist + score one attempt produced by the real-time stable-gesture
        pipeline (see app/services/realtime/). Unlike `score_attempt()`,
        the prediction here was ALREADY produced upstream (by the
        StableGestureDetector, itself fed by repeated calls into the same
        existing PredictionEngine used everywhere else) -- this method's
        job is turning that already-stable result into a structured,
        persisted, and scored assessment record.
        """
        expected_norm = expected_label.strip().upper()
        predicted_norm = predicted_label.strip().upper()
        is_correct = expected_norm == predicted_norm

        gesture_stability_score = (
            compute_gesture_stability_score(landmark_sequence) if landmark_sequence else 100.0
        )

        scores = score_breakdown(
            is_correct=is_correct,
            stable_confidence=stable_confidence,
            completion_time_seconds=completion_time_seconds,
            gesture_stability_score=gesture_stability_score,
            expected_label_probability=expected_label_probability,
        )

        feedback_state = PipelineFeedbackState(
            person_detected=(validation_facts or {}).get("person_detected", True),
            hand_detected=(validation_facts or {}).get("hand_detected", True),
            hand_complete=(validation_facts or {}).get("hand_complete", True),
            body_visible=(validation_facts or {}).get("body_visible", True),
            multiple_people=(validation_facts or {}).get("multiple_people", False),
            hand_centered=(validation_facts or {}).get("hand_centered", True),
            is_stable=True,
            stable_confidence=stable_confidence,
            completion_time_seconds=completion_time_seconds,
            unstable_frame_count=unstable_frame_count,
            invalid_frame_count=invalid_frame_count,
            gesture_stability_score=gesture_stability_score,
            is_correct=is_correct,
        )
        feedback_items = self.feedback_engine.evaluate_pipeline_state(feedback_state)
        feedback_dicts = [item.to_dict() for item in feedback_items]

        attempt = Attempt(
            user_id=user_id,
            session_id=session_id,
            expected_label=expected_norm,
            predicted_label=predicted_norm,
            confidence=stable_confidence,
            inference_time=inference_time,
            is_correct=is_correct,
            source="realtime",
            completion_time=completion_time_seconds,
            unstable_frame_count=unstable_frame_count,
            invalid_frame_count=invalid_frame_count,
            gesture_stability_score=gesture_stability_score,
            hand_shape_score=scores["hand_shape_score"],
            overall_assessment_score=scores["overall_assessment_score"],
            stable_confidence=stable_confidence,
            feedback_json=json.dumps(feedback_dicts),
        )
        db.add(attempt)

        session_accuracy = None
        session_attempt_count = None
        if session_id:
            session = (
                db.query(PracticeSession)
                .filter(PracticeSession.id == session_id, PracticeSession.user_id == user_id)
                .first()
            )
            if session is not None:
                session.total_attempts += 1
                if is_correct:
                    session.correct_attempts += 1
                session_accuracy = (
                    session.correct_attempts / session.total_attempts if session.total_attempts else 0.0
                )
                session_attempt_count = session.total_attempts

        db.commit()
        db.refresh(attempt)

        return {
            "attempt_id": attempt.id,
            "expected_label": expected_norm,
            "predicted_label": predicted_norm,
            "is_correct": is_correct,
            "stable_confidence": stable_confidence,
            "inference_time": inference_time,
            "completion_time_seconds": completion_time_seconds,
            "unstable_frame_count": unstable_frame_count,
            "invalid_frame_count": invalid_frame_count,
            "gesture_stability_score": gesture_stability_score,
            "hand_shape_score": scores["hand_shape_score"],
            "overall_assessment_score": scores["overall_assessment_score"],
            "session_accuracy": session_accuracy if session_accuracy is not None else (1.0 if is_correct else 0.0),
            "session_attempt_count": session_attempt_count if session_attempt_count is not None else 1,
            "feedback": feedback_dicts,
        }
