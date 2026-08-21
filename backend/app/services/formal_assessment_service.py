"""
formal_assessment_service.py
--------------------------------
Sprint 8 / Phases 1, 3, 5-16, 38, 42-43: the formal-assessment
lifecycle service. This is where "Practice" and "Formal Assessment"
genuinely diverge in behavior (see docs/formal_assessment.md) while
sharing the exact same AI engine calls Sprint 5's practice flow uses
(Phase 7) - `GestureService.predict()` -> `assessment_engine.assess()`,
called identically, imported from the same modules, never
reimplemented.

State machine (Phase 3):
    IN_PROGRESS -> SUBMITTED -> (PASSED | FAILED)
    IN_PROGRESS -> EXPIRED   (server-side time limit exceeded)
    IN_PROGRESS -> CANCELLED (learner abandons; not exposed as an
                               endpoint this sprint, but the status
                               exists so a future one can use it
                               without a schema change)
No other transition is permitted - `_ensure_in_progress()` is the only
place attempts are allowed to move out of IN_PROGRESS, and every
mutating method calls it first.
"""

import logging
import random
from datetime import datetime, timedelta, timezone

from app.ai.assessment import assessment_engine
from app.ai.ml.inference import realtime_pipeline
from app.core.config import settings
from app.repositories.assessment_attempt_repository import AssessmentAttemptRepository
from app.repositories.assessment_definition_repository import AssessmentDefinitionRepository
from app.services.exceptions import NoHandDetectedError
from app.services.formal_assessment_constants import (
    CAPTURE_ACCEPTED_MESSAGE, CAPTURE_REJECTED_MESSAGES, FORMAL_ASSESSMENT_ENGINE_VERSION,
    ITEM_SCORE_CORRECTNESS_WEIGHT, ITEM_SCORE_GESTURE_QUALITY_WEIGHT, ITEM_SCORE_STABILITY_WEIGHT,
    MEANINGFUL_ASSESSMENT_STATES,
)
from app.services.gesture_service import GestureService

logger = logging.getLogger(__name__)


class FormalAssessmentError(Exception):
    """Raised for any formal-assessment failure meant to become a 4xx."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


def _rt_key(attempt_id: str, item_id: int) -> str:
    """Namespaced separately from practice's plain session_id (Phase 1:
    formal assessment must never share in-memory state with practice)."""
    return f"formal:{attempt_id}:{item_id}"


class FormalAssessmentService:
    def __init__(self, db, gesture_service: GestureService | None = None):
        self.db = db
        self.definition_repo = AssessmentDefinitionRepository(db)
        self.attempt_repo = AssessmentAttemptRepository(db)
        # Dependency-injectable (matches AssessmentService's existing
        # pattern - see tests/test_assessment_integration.py), so tests
        # can substitute a MagicMock instead of running real MediaPipe
        # inference.
        self.gesture_service = gesture_service or GestureService()

    # ------------------------------------------------------------------
    # Phase 5: start
    # ------------------------------------------------------------------

    def start_attempt(self, user_id: str, assessment_id: str) -> dict:
        definition = self.definition_repo.get(assessment_id)
        if definition is None:
            raise FormalAssessmentError("Assessment not found.", 404)
        if not definition.is_active:
            raise FormalAssessmentError("This assessment is not currently active.", 409)
        if not definition.items:
            raise FormalAssessmentError("This assessment has no items configured.", 409)

        # Idempotent resume: an existing IN_PROGRESS attempt is either
        # still valid (return it, don't create a duplicate) or has
        # expired (close it out, then fall through to start a fresh one
        # if attempts remain).
        active = self.attempt_repo.get_active_attempt(user_id, assessment_id)
        if active is not None:
            if self._is_expired(active):
                self._expire(active)
                self.db.commit()
            else:
                return self._attempt_started_response(active, definition)

        existing_count = self.attempt_repo.count_attempts_for_user(user_id, assessment_id)
        if definition.max_attempts is not None and existing_count >= definition.max_attempts:
            raise FormalAssessmentError(
                f"Maximum attempts ({definition.max_attempts}) reached for this assessment.", 409
            )

        item_ids = [item.id for item in definition.items]
        order = list(item_ids)
        random.SystemRandom().shuffle(order)  # Phase 6: server-side randomization, persisted for reproducibility

        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(seconds=definition.time_limit_seconds) if definition.time_limit_seconds else None

        attempt = self.attempt_repo.create(
            assessment_id=assessment_id, user_id=user_id, attempt_number=existing_count + 1,
            status="IN_PROGRESS", started_at=now, expires_at=expires_at,
            passing_score_snapshot=definition.passing_score, item_order=order,
            assessment_engine_version=FORMAL_ASSESSMENT_ENGINE_VERSION,
        )
        self.db.commit()
        return self._attempt_started_response(attempt, definition)

    def _attempt_started_response(self, attempt, definition) -> dict:
        items_by_id = {item.id: item for item in definition.items}
        ordered_items = [
            {
                "assessment_item_id": item_id,
                "sign": items_by_id[item_id].lesson.sign,
                "lesson_id": items_by_id[item_id].lesson_id,
                # Phase 6: the learner needs to know WHICH sign to perform -
                # nothing else about the model/scoring is exposed here.
                "prompt": f"Perform the sign for {items_by_id[item_id].lesson.sign}.",
                "completed": self.attempt_repo.get_item_result(attempt.id, item_id) is not None,
            }
            for item_id in attempt.item_order
        ]
        return {
            "attempt_id": attempt.id,
            "assessment_id": attempt.assessment_id,
            "attempt_number": attempt.attempt_number,
            "status": attempt.status,
            "started_at": attempt.started_at.isoformat(),
            "expires_at": attempt.expires_at.isoformat() if attempt.expires_at else None,
            "passing_score": attempt.passing_score_snapshot,
            "items": ordered_items,
        }

    # ------------------------------------------------------------------
    # Ownership + state guards (Phase 9, 48)
    # ------------------------------------------------------------------

    def _get_owned_attempt(self, user_id: str, attempt_id: str):
        attempt = self.attempt_repo.get(attempt_id)
        if attempt is None:
            raise FormalAssessmentError("Assessment attempt not found.", 404)
        if attempt.user_id != user_id:
            # Phase 48: never reveal that the attempt exists but belongs
            # to someone else - 404, not 403, so an attacker enumerating
            # attempt IDs learns nothing about which ones are real.
            raise FormalAssessmentError("Assessment attempt not found.", 404)
        return attempt

    def _is_expired(self, attempt) -> bool:
        if attempt.expires_at is None:
            return False
        return datetime.now(timezone.utc) > attempt.expires_at

    def _expire(self, attempt) -> None:
        attempt.status = "EXPIRED"
        attempt.submitted_at = datetime.now(timezone.utc)
        attempt.duration_seconds = (attempt.submitted_at - attempt.started_at).total_seconds()
        self.db.flush()

    def _ensure_in_progress(self, attempt):
        """Phase 3/16: the only gate that allows further mutation of an
        attempt. Server-side expiry is checked HERE, on every mutating
        call, not just at submission - a client can't keep an expired
        attempt alive by simply not calling /submit."""
        if attempt.status != "IN_PROGRESS":
            raise FormalAssessmentError(f"This attempt is {attempt.status.lower()} and cannot be modified.", 409)
        if self._is_expired(attempt):
            self._expire(attempt)
            self.db.commit()
            raise FormalAssessmentError("This assessment attempt has expired.", 409)

    # ------------------------------------------------------------------
    # Phase 7-10: item capture (live-frame + submit-item)
    # ------------------------------------------------------------------

    def start_item_capture(self, user_id: str, attempt_id: str, assessment_item_id: int) -> None:
        """Opens an in-memory realtime session for this item, exactly
        like practice's /practice/start does for a lesson - Phase 7's
        temporal-stability reuse."""
        attempt = self._get_owned_attempt(user_id, attempt_id)
        self._ensure_in_progress(attempt)
        self._ensure_item_belongs(attempt, assessment_item_id)
        if self.attempt_repo.get_item_result(attempt_id, assessment_item_id) is not None:
            raise FormalAssessmentError("This item has already been captured for this attempt.", 409)
        realtime_pipeline.create_session(_rt_key(attempt_id, assessment_item_id))

    def process_item_live_frame(self, user_id: str, attempt_id: str, assessment_item_id: int, frame) -> dict:
        """Phase 7-8: identical temporal-stability pipeline as practice's
        live-frame endpoint; the response IS already the Phase 8
        minimal-feedback shape (capture state only, no correction
        detail) - realtime_pipeline's frame result never included
        per-finger correction to begin with."""
        attempt = self._get_owned_attempt(user_id, attempt_id)
        self._ensure_in_progress(attempt)
        rt_session = realtime_pipeline.get_session(_rt_key(attempt_id, assessment_item_id))
        if rt_session is None:
            raise FormalAssessmentError("No active capture session for this item. Call start first.", 409)
        result = rt_session.process_frame(frame)
        return result.to_dict()

    def _ensure_item_belongs(self, attempt, assessment_item_id: int) -> None:
        if assessment_item_id not in attempt.item_order:
            raise FormalAssessmentError("This item does not belong to this assessment attempt.", 400)

    def submit_item(self, user_id: str, attempt_id: str, assessment_item_id: int, image_bytes: bytes) -> dict:
        """
        Phase 9-10: the ONLY trusted path to an `AssessmentItemResult`.
        Every scored field comes from `assessment_engine.assess()`'s
        real output - nothing here is ever taken from the request body
        besides the raw image bytes themselves.
        """
        attempt = self._get_owned_attempt(user_id, attempt_id)
        self._ensure_in_progress(attempt)
        self._ensure_item_belongs(attempt, assessment_item_id)

        # Phase 10: idempotent - a retried HTTP request for an
        # already-captured item returns the existing result rather than
        # re-scoring or erroring.
        existing = self.attempt_repo.get_item_result(attempt_id, assessment_item_id)
        if existing is not None:
            return {
                "accepted": True, "already_captured": True, "message": CAPTURE_ACCEPTED_MESSAGE,
                "assessment_item_id": assessment_item_id,
            }

        item = self.definition_repo.get_item(assessment_item_id)
        if item is None or item.assessment_id != attempt.assessment_id:
            raise FormalAssessmentError("This item does not belong to this assessment attempt.", 400)
        expected_sign = item.lesson.sign

        try:
            prediction = self.gesture_service.predict(image_bytes)
        except NoHandDetectedError:
            return {
                "accepted": False, "state": "NO_HAND", "message": CAPTURE_REJECTED_MESSAGES["NO_HAND"],
                "assessment_item_id": assessment_item_id,
            }

        rt_session = realtime_pipeline.get_session(_rt_key(attempt_id, assessment_item_id))
        stability_score_0_1 = rt_session.get_stability_score() if rt_session else 1.0

        result = assessment_engine.assess(
            expected_sign=expected_sign, predicted_sign=prediction.gesture,
            classification_confidence=prediction.confidence, landmarks=getattr(prediction, "landmarks", None),
            frame_status="ok", stability_score_0_1=stability_score_0_1, model_version=prediction.model_version,
            confidence_threshold=settings.CONFIDENCE_THRESHOLD,
        )

        if result.state not in MEANINGFUL_ASSESSMENT_STATES:
            # Phase 8: capture not accepted - no item_result persisted,
            # learner may retry. Only a genuine, stable, confident
            # classification attempt "uses" the item.
            message = CAPTURE_REJECTED_MESSAGES.get(result.state, "Capture not accepted. Please try again.")
            return {
                "accepted": False, "state": result.state, "message": message,
                "assessment_item_id": assessment_item_id,
            }

        item_score = self._compute_item_score(
            is_correct=(prediction.gesture == expected_sign),
            gesture_quality_score=result.gesture_quality_score, stability_score_0_1=stability_score_0_1,
        )

        try:
            self.attempt_repo.add_item_result(
                attempt_id=attempt_id, assessment_item_id=assessment_item_id, expected_gesture=expected_sign,
                predicted_gesture=prediction.gesture, classification_confidence=prediction.confidence,
                gesture_quality_score=result.gesture_quality_score, stability_score=stability_score_0_1,
                item_score=item_score, is_correct=(prediction.gesture == expected_sign),
                assessment_state=result.state,
            )
            self.db.commit()
        except Exception:
            # Phase 10/43: a concurrent duplicate insert hits the unique
            # constraint (attempt_id, assessment_item_id) - treat exactly
            # like the "already captured" idempotent-return case above,
            # never a 500.
            self.db.rollback()
            existing = self.attempt_repo.get_item_result(attempt_id, assessment_item_id)
            if existing is not None:
                return {
                    "accepted": True, "already_captured": True, "message": CAPTURE_ACCEPTED_MESSAGE,
                    "assessment_item_id": assessment_item_id,
                }
            raise

        if rt_session:
            realtime_pipeline.remove_session(_rt_key(attempt_id, assessment_item_id))

        return {
            "accepted": True, "already_captured": False, "message": CAPTURE_ACCEPTED_MESSAGE,
            "assessment_item_id": assessment_item_id,
        }

    @staticmethod
    def _compute_item_score(*, is_correct: bool, gesture_quality_score: float | None, stability_score_0_1: float | None) -> float:
        """Phase 11: documented formula - see formal_assessment_constants.py."""
        correctness_component = 100.0 if is_correct else 0.0
        quality_component = gesture_quality_score if gesture_quality_score is not None else 0.0
        stability_component = (stability_score_0_1 if stability_score_0_1 is not None else 0.0) * 100.0

        score = (
            ITEM_SCORE_CORRECTNESS_WEIGHT * correctness_component
            + ITEM_SCORE_GESTURE_QUALITY_WEIGHT * quality_component
            + ITEM_SCORE_STABILITY_WEIGHT * stability_component
        )
        return round(min(max(score, 0.0), 100.0), 2)

    # ------------------------------------------------------------------
    # Phase 9, 12-13, 42: finalize / submit
    # ------------------------------------------------------------------

    def submit_attempt(self, user_id: str, attempt_id: str) -> dict:
        attempt = self._get_owned_attempt(user_id, attempt_id)
        self._ensure_in_progress(attempt)

        definition = self.definition_repo.get(attempt.assessment_id)
        required_item_ids = [item.id for item in definition.items if item.is_required]
        results_by_item = {r.assessment_item_id: r for r in attempt.item_results}

        missing_required = [
            {"assessment_item_id": item_id, "sign": next(i.lesson.sign for i in definition.items if i.id == item_id)}
            for item_id in required_item_ids if item_id not in results_by_item
        ]
        if missing_required:
            raise FormalAssessmentError(
                "Cannot submit: required items have not been captured yet: "
                + ", ".join(m["sign"] for m in missing_required),
                400,
            )

        weight_by_item = {item.id: item.weight for item in definition.items}
        total_weight = sum(weight_by_item[item_id] for item_id in results_by_item)
        if total_weight <= 0:
            raise FormalAssessmentError("No scoreable items were captured for this attempt.", 400)

        weighted_sum = sum(
            results_by_item[item_id].item_score * weight_by_item[item_id] for item_id in results_by_item
        )
        final_score = round(weighted_sum / total_weight, 2)
        passed = final_score >= attempt.passing_score_snapshot

        now = datetime.now(timezone.utc)
        attempt.submitted_at = now
        attempt.duration_seconds = round((now - attempt.started_at).total_seconds(), 2)
        attempt.score = final_score
        attempt.passed = passed
        attempt.status = "PASSED" if passed else "FAILED"

        try:
            self.db.commit()
        except Exception:
            self.db.rollback()
            logger.exception("Formal assessment submission failed to commit for attempt_id=%s", attempt_id)
            raise

        return self.get_attempt_result(user_id, attempt_id)

    # ------------------------------------------------------------------
    # Phase 14, 34: attempt history / result detail
    # ------------------------------------------------------------------

    def get_attempt_result(self, user_id: str, attempt_id: str) -> dict:
        attempt = self._get_owned_attempt(user_id, attempt_id)
        item_results = [
            {
                "assessment_item_id": r.assessment_item_id, "expected_gesture": r.expected_gesture,
                "predicted_gesture": r.predicted_gesture, "is_correct": r.is_correct,
                "item_score": r.item_score, "gesture_quality_score": r.gesture_quality_score,
                "stability_score": r.stability_score, "classification_confidence": r.classification_confidence,
                "assessment_state": r.assessment_state,
            }
            for r in sorted(attempt.item_results, key=lambda r: r.assessment_item_id)
        ]
        return {
            "attempt_id": attempt.id, "assessment_id": attempt.assessment_id,
            "attempt_number": attempt.attempt_number, "status": attempt.status,
            "score": attempt.score, "passed": attempt.passed,
            "passing_score": attempt.passing_score_snapshot,
            "started_at": attempt.started_at.isoformat(),
            "submitted_at": attempt.submitted_at.isoformat() if attempt.submitted_at else None,
            "duration_seconds": attempt.duration_seconds,
            "item_results": item_results if attempt.status not in ("IN_PROGRESS",) else None,  # Phase 8: detail only after submission
        }

    def list_attempts(self, user_id: str, assessment_id: str) -> list[dict]:
        attempts = self.attempt_repo.list_for_user(user_id, assessment_id)
        return [
            {
                "attempt_id": a.id, "attempt_number": a.attempt_number, "status": a.status,
                "score": a.score, "passed": a.passed, "started_at": a.started_at.isoformat(),
                "submitted_at": a.submitted_at.isoformat() if a.submitted_at else None,
                "duration_seconds": a.duration_seconds,
            }
            for a in attempts
        ]
