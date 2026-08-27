"""
AdminAssessmentService -- CRUD for admin-authored Assessments (Part 7-10
of the spec): create/edit/delete/publish, for both PICTURE and PRACTICE
types. Reuses the same `Assessment`/`AssessmentQuestion` tables the
learner-flow (learner_assessment_service.py) reads from -- there is no
separate/duplicate assessment-definition system for admin vs. self-assessments.
"""

from __future__ import annotations

from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.assessment_entities import (
    ASSESSMENT_STATUS_DRAFT,
    ASSESSMENT_STATUS_PUBLISHED,
    ASSESSMENT_STATUS_UNPUBLISHED,
    ASSESSMENT_TYPE_PICTURE,
    ASSESSMENT_TYPE_PRACTICE,
    Assessment,
    AssessmentAttempt,
    AssessmentQuestion,
)

ALPHABET = [chr(c) for c in range(ord("A"), ord("Z") + 1)]


class AssessmentNotFoundError(Exception):
    pass


class InvalidAssessmentConfigError(Exception):
    pass


class AssessmentPermissionError(Exception):
    """Raised when a non-admin actor (e.g. an Instructor) tries to
    modify/view results for an assessment they didn't create. Admins
    bypass this check entirely -- see `_check_ownership()`."""

    pass


class AdminAssessmentService:
    def create_practice_assessment(
        self,
        db: Session,
        created_by: str,
        title: str,
        description: str,
        gestures: List[str],
        passing_score: float = 75.0,
        time_limit_seconds: Optional[int] = None,
        randomize_questions: bool = True,
    ) -> Assessment:
        gestures = [g.strip().upper() for g in gestures if g.strip()]
        if not gestures:
            raise InvalidAssessmentConfigError("At least one gesture must be selected.")
        invalid = [g for g in gestures if g not in ALPHABET]
        if invalid:
            raise InvalidAssessmentConfigError(f"Unsupported gesture(s): {', '.join(invalid)}")

        assessment = Assessment(
            title=title.strip(),
            description=description.strip() if description else None,
            type=ASSESSMENT_TYPE_PRACTICE,
            passing_score=passing_score,
            question_count=len(gestures),
            time_limit_seconds=time_limit_seconds,
            randomize_questions=randomize_questions,
            randomize_options=False,
            status=ASSESSMENT_STATUS_DRAFT,
            created_by=created_by,
        )
        db.add(assessment)
        db.flush()

        for i, gesture in enumerate(gestures):
            db.add(AssessmentQuestion(assessment_id=assessment.id, order=i, gesture=gesture))

        db.commit()
        db.refresh(assessment)
        return assessment

    def create_picture_assessment(
        self,
        db: Session,
        created_by: str,
        title: str,
        description: str,
        questions: List[dict],  # [{"image_label": "A", "options": ["A","B","C","D"]}, ...]
        passing_score: float = 70.0,
        time_limit_seconds: Optional[int] = None,
        randomize_questions: bool = True,
        randomize_options: bool = True,
    ) -> Assessment:
        if not questions:
            raise InvalidAssessmentConfigError("At least one question must be selected.")

        for q in questions:
            image_label = (q.get("image_label") or "").strip().upper()
            if image_label not in ALPHABET:
                raise InvalidAssessmentConfigError(f"Unsupported gesture image: {image_label}")
            options = [o.strip().upper() for o in q.get("options", []) if o.strip()]
            if image_label not in options:
                options.append(image_label)
            if len(options) < 2:
                raise InvalidAssessmentConfigError(
                    f"Question for '{image_label}' needs at least 2 answer options."
                )

        assessment = Assessment(
            title=title.strip(),
            description=description.strip() if description else None,
            type=ASSESSMENT_TYPE_PICTURE,
            passing_score=passing_score,
            question_count=len(questions),
            time_limit_seconds=time_limit_seconds,
            randomize_questions=randomize_questions,
            randomize_options=randomize_options,
            status=ASSESSMENT_STATUS_DRAFT,
            created_by=created_by,
        )
        db.add(assessment)
        db.flush()

        for i, q in enumerate(questions):
            image_label = q["image_label"].strip().upper()
            options = [o.strip().upper() for o in q.get("options", []) if o.strip()]
            if image_label not in options:
                options.append(image_label)
            db.add(
                AssessmentQuestion(
                    assessment_id=assessment.id,
                    order=i,
                    image_label=image_label,
                    options=",".join(options),
                    correct_answer=image_label,
                )
            )

        db.commit()
        db.refresh(assessment)
        return assessment

    def update_assessment(
        self,
        db: Session,
        assessment_id: str,
        *,
        actor=None,
        title: Optional[str] = None,
        description: Optional[str] = None,
        passing_score: Optional[float] = None,
        time_limit_seconds: Optional[int] = None,
        randomize_questions: Optional[bool] = None,
        randomize_options: Optional[bool] = None,
    ) -> Assessment:
        assessment = self._get_or_raise(db, assessment_id)
        self._check_ownership(assessment, actor)
        if title is not None:
            assessment.title = title.strip()
        if description is not None:
            assessment.description = description.strip()
        if passing_score is not None:
            assessment.passing_score = passing_score
        if time_limit_seconds is not None:
            assessment.time_limit_seconds = time_limit_seconds
        if randomize_questions is not None:
            assessment.randomize_questions = randomize_questions
        if randomize_options is not None:
            assessment.randomize_options = randomize_options
        db.commit()
        db.refresh(assessment)
        return assessment

    def publish(self, db: Session, assessment_id: str, actor=None) -> Assessment:
        assessment = self._get_or_raise(db, assessment_id)
        self._check_ownership(assessment, actor)
        if not assessment.questions:
            raise InvalidAssessmentConfigError("Cannot publish an assessment with no questions.")
        assessment.status = ASSESSMENT_STATUS_PUBLISHED
        db.commit()
        db.refresh(assessment)
        return assessment

    def unpublish(self, db: Session, assessment_id: str, actor=None) -> Assessment:
        assessment = self._get_or_raise(db, assessment_id)
        self._check_ownership(assessment, actor)
        assessment.status = ASSESSMENT_STATUS_UNPUBLISHED
        db.commit()
        db.refresh(assessment)
        return assessment

    def delete(self, db: Session, assessment_id: str, actor=None) -> None:
        assessment = self._get_or_raise(db, assessment_id)
        self._check_ownership(assessment, actor)
        db.delete(assessment)
        db.commit()

    def list_assessments(self, db: Session, created_by: Optional[str] = None) -> List[Assessment]:
        query = db.query(Assessment).filter(Assessment.is_self_assessment.is_(False))
        if created_by:
            query = query.filter(Assessment.created_by == created_by)
        return query.order_by(Assessment.created_at.desc()).all()

    def get(self, db: Session, assessment_id: str) -> Assessment:
        return self._get_or_raise(db, assessment_id)

    def get_results(self, db: Session, assessment_id: str, actor=None) -> List[AssessmentAttempt]:
        assessment = self._get_or_raise(db, assessment_id)
        self._check_ownership(assessment, actor)
        return (
            db.query(AssessmentAttempt)
            .filter(AssessmentAttempt.assessment_id == assessment_id, AssessmentAttempt.completed_at.isnot(None))
            .order_by(AssessmentAttempt.completed_at.desc())
            .all()
        )

    @staticmethod
    def _check_ownership(assessment: Assessment, actor) -> None:
        """Admins may manage any assessment. Everyone else (e.g. an
        Instructor using the shared builder) may only manage assessments
        they personally created. `actor=None` skips the check (used by
        internal/test call sites that don't have a real user)."""
        if actor is None:
            return
        if getattr(actor, "role", None) == "admin":
            return
        if assessment.created_by != actor.id:
            raise AssessmentPermissionError("You can only manage assessments you created.")

    @staticmethod
    def _get_or_raise(db: Session, assessment_id: str) -> Assessment:
        assessment = db.query(Assessment).filter(Assessment.id == assessment_id).first()
        if assessment is None:
            raise AssessmentNotFoundError(f"Assessment not found: {assessment_id}")
        return assessment
