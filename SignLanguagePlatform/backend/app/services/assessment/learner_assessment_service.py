"""
LearnerAssessmentService -- the learner-facing assessment-taking flow
(Part 4, 8, 9 of the spec): start an attempt, fetch the next question ONE
AT A TIME, submit an answer, complete the attempt (scoring + pass/fail +
certificate issuance).

Ownership is enforced everywhere: every lookup here filters by
`user_id`, so a learner can never fetch or answer another learner's
attempt (mentor requirement #16) -- this is a backend guarantee, not
just a frontend one.

PRACTICE-type questions never expose a reference image to the learner
(enforced by simply never returning `image_label`/image URL for
practice-type questions in `get_next_question()` below) -- only the
target letter's NAME is revealed as the instruction text, matching
"Sign this letter: A" in the spec. The camera/hand-landmark/model
pipeline used to score the answer is the exact same one used everywhere
else (PredictionEngine via the frontend's existing real-time pipeline;
this service only receives the already-predicted/stable result and
scores + persists it, exactly like `AssessmentEngine.score_stable_attempt`
does for practice-mode attempts).
"""

from __future__ import annotations

import random
from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.assessment_entities import (
    ASSESSMENT_STATUS_PUBLISHED,
    ASSESSMENT_TYPE_PICTURE,
    ASSESSMENT_TYPE_PRACTICE,
    Assessment,
    AssessmentAnswer,
    AssessmentAttempt,
    AssessmentQuestion,
)
from app.services.certificates.certificate_service import CertificateService
from app.services.realtime.stability_scoring import compute_gesture_stability_score

ALPHABET = [chr(c) for c in range(ord("A"), ord("Z") + 1)]
DEFAULT_SELF_ASSESSMENT_PASSING_SCORE = 75.0
DEFAULT_PICTURE_OPTION_COUNT = 4


class AssessmentAccessError(Exception):
    pass


class AssessmentStateError(Exception):
    pass


class LearnerAssessmentService:
    def __init__(self, certificate_service: Optional[CertificateService] = None):
        self.certificate_service = certificate_service or CertificateService()

    # ------------------------------------------------------------------ #
    # Self-assessment creation (learner's own ad-hoc test -- Part 4)
    # ------------------------------------------------------------------ #
    def create_self_assessment(
        self,
        db: Session,
        question_count: int = 10,
        passing_score: float = DEFAULT_SELF_ASSESSMENT_PASSING_SCORE,
        assessment_type: str = ASSESSMENT_TYPE_PRACTICE,
    ) -> Assessment:
        question_count = max(1, min(question_count, len(ALPHABET)))
        gestures = random.sample(ALPHABET, question_count)

        if assessment_type == ASSESSMENT_TYPE_PICTURE:
            return self._create_self_picture_assessment(db, gestures, passing_score)
        return self._create_self_practice_assessment(db, gestures, passing_score)

    def _create_self_practice_assessment(
        self, db: Session, gestures: List[str], passing_score: float
    ) -> Assessment:
        assessment = Assessment(
            title="Self-Assessment: ASL Alphabet (Practice)",
            description=(
                "You will be shown sign language letters one at a time. Perform each gesture in "
                "front of the camera without looking at a reference image."
            ),
            type=ASSESSMENT_TYPE_PRACTICE,
            passing_score=passing_score,
            question_count=len(gestures),
            randomize_questions=False,  # already randomized via random.sample above
            randomize_options=False,
            status=ASSESSMENT_STATUS_PUBLISHED,
            is_self_assessment=True,
            created_by=None,
        )
        db.add(assessment)
        db.flush()

        for i, gesture in enumerate(gestures):
            db.add(AssessmentQuestion(assessment_id=assessment.id, order=i, gesture=gesture))

        db.commit()
        db.refresh(assessment)
        return assessment

    def _create_self_picture_assessment(
        self, db: Session, gestures: List[str], passing_score: float
    ) -> Assessment:
        assessment = Assessment(
            title="Self-Assessment: ASL Alphabet (Picture)",
            description=(
                "You will be shown a reference image for a sign language letter and asked to "
                "identify it from multiple-choice options."
            ),
            type=ASSESSMENT_TYPE_PICTURE,
            passing_score=passing_score,
            question_count=len(gestures),
            randomize_questions=False,
            randomize_options=True,
            status=ASSESSMENT_STATUS_PUBLISHED,
            is_self_assessment=True,
            created_by=None,
        )
        db.add(assessment)
        db.flush()

        for i, correct_letter in enumerate(gestures):
            distractor_pool = [g for g in ALPHABET if g != correct_letter]
            distractors = random.sample(
                distractor_pool, min(DEFAULT_PICTURE_OPTION_COUNT - 1, len(distractor_pool))
            )
            options = distractors + [correct_letter]
            random.shuffle(options)
            db.add(
                AssessmentQuestion(
                    assessment_id=assessment.id,
                    order=i,
                    image_label=correct_letter,
                    options=",".join(options),
                    correct_answer=correct_letter,
                )
            )

        db.commit()
        db.refresh(assessment)
        return assessment

    # ------------------------------------------------------------------ #
    # Taking an assessment
    # ------------------------------------------------------------------ #
    def start_attempt(self, db: Session, user_id: str, assessment_id: str) -> AssessmentAttempt:
        assessment = db.query(Assessment).filter(Assessment.id == assessment_id).first()
        if assessment is None:
            raise AssessmentAccessError("Assessment not found.")
        if assessment.status != ASSESSMENT_STATUS_PUBLISHED:
            raise AssessmentAccessError("This assessment is not currently available.")

        questions = list(assessment.questions)
        if assessment.randomize_questions:
            random.shuffle(questions)
        question_ids = [q.id for q in questions]

        attempt = AssessmentAttempt(
            user_id=user_id,
            assessment_id=assessment_id,
            total_questions=len(question_ids),
            passing_score_snapshot=assessment.passing_score,
            question_sequence=",".join(question_ids),
        )
        db.add(attempt)
        db.commit()
        db.refresh(attempt)
        return attempt

    def get_next_question(self, db: Session, user_id: str, attempt_id: str) -> Optional[dict]:
        attempt = self._get_owned_attempt(db, user_id, attempt_id)
        if attempt.is_complete():
            return None

        sequence = (attempt.question_sequence or "").split(",")
        answered_question_ids = {a.question_id for a in attempt.answers}
        next_question_id = next((qid for qid in sequence if qid not in answered_question_ids), None)
        if next_question_id is None:
            return None

        question = (
            db.query(AssessmentQuestion).filter(AssessmentQuestion.id == next_question_id).first()
        )
        if question is None:
            return None

        answered_so_far = len(answered_question_ids)
        base = {
            "question_id": question.id,
            "question_number": answered_so_far + 1,
            "total_questions": attempt.total_questions,
            "type": attempt.assessment.type,
        }

        if attempt.assessment.type == ASSESSMENT_TYPE_PICTURE:
            options = question.options_list()
            if attempt.assessment.randomize_options:
                options = options.copy()
                random.shuffle(options)
            return {
                **base,
                "prompt": "What alphabet/sign is shown?",
                "image_label": question.image_label,
                "options": options,
            }

        # PRACTICE type -- deliberately NEVER include a reference image.
        return {
            **base,
            "prompt": f"Sign this letter: {question.gesture}",
            "target_letter": question.gesture,
        }

    def submit_picture_answer(
        self, db: Session, user_id: str, attempt_id: str, question_id: str, selected_option: str
    ) -> dict:
        attempt = self._get_owned_attempt(db, user_id, attempt_id)
        question = self._get_question_or_raise(db, attempt, question_id)
        selected = selected_option.strip().upper()
        is_correct = selected == (question.correct_answer or "").strip().upper()

        answer = AssessmentAnswer(
            attempt_id=attempt.id,
            question_id=question.id,
            question_order=question.order,
            expected_gesture=question.correct_answer or question.image_label,
            predicted_or_selected=selected,
            is_correct=is_correct,
        )
        db.add(answer)
        db.commit()
        return {"question_id": question.id, "is_correct": is_correct}

    def submit_practice_answer(
        self,
        db: Session,
        user_id: str,
        attempt_id: str,
        question_id: str,
        predicted_label: str,
        stable_confidence: Optional[float] = None,
        response_time_seconds: Optional[float] = None,
        landmark_sequence: Optional[List[List[float]]] = None,
        feedback: Optional[list] = None,
    ) -> dict:
        import json

        attempt = self._get_owned_attempt(db, user_id, attempt_id)
        question = self._get_question_or_raise(db, attempt, question_id)
        predicted = predicted_label.strip().upper()
        expected = (question.gesture or "").strip().upper()
        is_correct = predicted == expected

        stability_score = (
            compute_gesture_stability_score(landmark_sequence) if landmark_sequence else None
        )

        answer = AssessmentAnswer(
            attempt_id=attempt.id,
            question_id=question.id,
            question_order=question.order,
            expected_gesture=expected,
            predicted_or_selected=predicted,
            is_correct=is_correct,
            confidence=stable_confidence,
            response_time_seconds=response_time_seconds,
            stability_score=stability_score,
            feedback_json=json.dumps(feedback) if feedback else None,
        )
        db.add(answer)
        db.commit()
        return {"question_id": question.id, "is_correct": is_correct}

    def complete_attempt(self, db: Session, user_id: str, attempt_id: str) -> dict:
        attempt = self._get_owned_attempt(db, user_id, attempt_id)
        if attempt.is_complete():
            summary = self._attempt_summary(attempt)
            summary["certificate_id"] = attempt.certificate.id if attempt.certificate else None
            return summary

        answers = list(attempt.answers)
        total = attempt.total_questions or len(answers)
        correct = sum(1 for a in answers if a.is_correct)
        incorrect = len(answers) - correct
        score = round((correct / total) * 100, 2) if total else 0.0
        passed = score >= attempt.passing_score_snapshot

        confidences = [a.confidence for a in answers if a.confidence is not None]
        response_times = [a.response_time_seconds for a in answers if a.response_time_seconds is not None]

        attempt.completed_at = datetime.utcnow()
        attempt.score = score
        attempt.passed = passed
        attempt.correct_answers = correct
        attempt.incorrect_answers = incorrect
        attempt.average_confidence = (sum(confidences) / len(confidences)) if confidences else None
        attempt.average_response_time = (sum(response_times) / len(response_times)) if response_times else None
        db.commit()
        db.refresh(attempt)

        certificate = self.certificate_service.issue_if_passed(db, attempt)

        summary = self._attempt_summary(attempt)
        summary["certificate_id"] = certificate.id if certificate else None
        return summary

    def get_attempt_result(self, db: Session, user_id: str, attempt_id: str) -> dict:
        attempt = self._get_owned_attempt(db, user_id, attempt_id)
        summary = self._attempt_summary(attempt)
        summary["answers"] = [
            {
                "expected": a.expected_gesture,
                "predicted_or_selected": a.predicted_or_selected,
                "is_correct": a.is_correct,
                "confidence": a.confidence,
                "response_time_seconds": a.response_time_seconds,
                "stability_score": a.stability_score,
            }
            for a in attempt.answers
        ]
        return summary

    def list_user_attempts(self, db: Session, user_id: str) -> List[AssessmentAttempt]:
        return (
            db.query(AssessmentAttempt)
            .filter(AssessmentAttempt.user_id == user_id, AssessmentAttempt.completed_at.isnot(None))
            .order_by(AssessmentAttempt.completed_at.desc())
            .all()
        )

    # ------------------------------------------------------------------ #
    @staticmethod
    def _get_owned_attempt(db: Session, user_id: str, attempt_id: str) -> AssessmentAttempt:
        attempt = (
            db.query(AssessmentAttempt)
            .filter(AssessmentAttempt.id == attempt_id, AssessmentAttempt.user_id == user_id)
            .first()
        )
        if attempt is None:
            raise AssessmentAccessError("Assessment attempt not found for this user.")
        return attempt

    @staticmethod
    def _get_question_or_raise(
        db: Session, attempt: AssessmentAttempt, question_id: str
    ) -> AssessmentQuestion:
        question = (
            db.query(AssessmentQuestion)
            .filter(
                AssessmentQuestion.id == question_id,
                AssessmentQuestion.assessment_id == attempt.assessment_id,
            )
            .first()
        )
        if question is None:
            raise AssessmentStateError("Question does not belong to this assessment attempt.")
        already_answered = any(a.question_id == question_id for a in attempt.answers)
        if already_answered:
            raise AssessmentStateError("This question has already been answered.")
        return question

    @staticmethod
    def _attempt_summary(attempt: AssessmentAttempt) -> dict:
        return {
            "attempt_id": attempt.id,
            "assessment_id": attempt.assessment_id,
            "assessment_title": attempt.assessment.title,
            "started_at": attempt.started_at.isoformat(),
            "completed_at": attempt.completed_at.isoformat() if attempt.completed_at else None,
            "score": attempt.score,
            "passed": attempt.passed,
            "total_questions": attempt.total_questions,
            "correct_answers": attempt.correct_answers,
            "incorrect_answers": attempt.incorrect_answers,
            "average_confidence": attempt.average_confidence,
            "average_response_time": attempt.average_response_time,
            "passing_score": attempt.passing_score_snapshot,
        }
