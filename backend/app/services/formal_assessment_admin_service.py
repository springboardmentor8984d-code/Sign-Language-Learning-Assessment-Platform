"""
formal_assessment_admin_service.py
--------------------------------------
Sprint 8 / Phase 4, 37-38: administrator-authorized assessment
definition/item management. Authorization itself happens at the route
layer (`require_role(UserRole.administrator)`, same as every other
Sprint 7 admin endpoint) - this service enforces the DOMAIN rules that
are true regardless of who's calling: an item must reference a
genuinely AI-assessable lesson (Phase 4), and a definition's
scoring-relevant shape can't be silently rewritten once real attempts
exist against it (Phase 38).
"""

from app.database.models import RecognitionMode
from app.repositories.assessment_definition_repository import AssessmentDefinitionRepository
from app.repositories.course_repository import CourseRepository


class FormalAssessmentAdminError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


class FormalAssessmentAdminService:
    def __init__(self, db):
        self.db = db
        self.definition_repo = AssessmentDefinitionRepository(db)
        self.course_repo = CourseRepository(db)

    def create_definition(self, *, course_id: str, title: str, description: str = "",
                           passing_score: float = 70.0, max_attempts: int | None = None,
                           time_limit_seconds: int | None = None) -> dict:
        course = self.course_repo.get_course(course_id)
        if course is None:
            raise FormalAssessmentAdminError(f"Course '{course_id}' not found.", 404)
        if not (0 <= passing_score <= 100):
            raise FormalAssessmentAdminError("passing_score must be between 0 and 100.", 400)
        if max_attempts is not None and max_attempts < 1:
            raise FormalAssessmentAdminError("max_attempts must be at least 1 if set.", 400)
        if time_limit_seconds is not None and time_limit_seconds < 30:
            raise FormalAssessmentAdminError("time_limit_seconds must be at least 30 if set.", 400)

        definition = self.definition_repo.create(
            course_id=course_id, title=title, description=description, passing_score=passing_score,
            max_attempts=max_attempts, time_limit_seconds=time_limit_seconds, is_active=False,
        )
        self.db.commit()
        return self._to_dict(definition)

    def update_definition(self, assessment_id: str, **fields) -> dict:
        """
        Phase 38: if the assessment already has historical attempts,
        only non-scoring-relevant fields (title, description) may be
        edited - passing_score/max_attempts/time_limit_seconds are
        frozen (each historical attempt already snapshotted the
        passing_score that applied to it, but max_attempts/
        time_limit_seconds are enforced live against the CURRENT
        definition, so changing them retroactively would alter what
        "attempt 2 of 3" meant for someone mid-sequence - not allowed).
        """
        definition = self.definition_repo.get(assessment_id)
        if definition is None:
            raise FormalAssessmentAdminError("Assessment not found.", 404)

        scoring_fields = {"passing_score", "max_attempts", "time_limit_seconds"}
        has_attempts = self.definition_repo.has_attempts(assessment_id)
        if has_attempts and (scoring_fields & fields.keys()):
            raise FormalAssessmentAdminError(
                "This assessment already has attempts recorded against it - "
                "passing_score/max_attempts/time_limit_seconds can no longer be changed. "
                "Create a new assessment definition instead.",
                409,
            )

        for key, value in fields.items():
            if value is not None:
                setattr(definition, key, value)
        self.db.commit()
        return self._to_dict(definition)

    def set_active(self, assessment_id: str, is_active: bool) -> dict:
        definition = self.definition_repo.get(assessment_id)
        if definition is None:
            raise FormalAssessmentAdminError("Assessment not found.", 404)
        if is_active and not definition.items:
            raise FormalAssessmentAdminError("Cannot activate an assessment with no items configured.", 409)
        definition.is_active = is_active
        self.db.commit()
        return self._to_dict(definition)

    def add_item(self, assessment_id: str, *, lesson_id: int, weight: float = 1.0, is_required: bool = True) -> dict:
        definition = self.definition_repo.get(assessment_id)
        if definition is None:
            raise FormalAssessmentAdminError("Assessment not found.", 404)
        if self.definition_repo.has_attempts(assessment_id):
            raise FormalAssessmentAdminError(
                "This assessment already has attempts recorded - items can no longer be added/removed. "
                "Create a new assessment definition instead.",
                409,
            )

        lesson = self.course_repo.get_lesson(lesson_id)
        if lesson is None:
            raise FormalAssessmentAdminError(f"Lesson {lesson_id} not found.", 404)
        # Phase 4's hard rule: never silently include an AI-unassessable
        # sign as a machine-scored item.
        if lesson.recognition_mode != RecognitionMode.static or not lesson.recognition_available or not lesson.practice_enabled:
            raise FormalAssessmentAdminError(
                f"Lesson {lesson_id} ('{lesson.sign}') is not currently AI-assessable "
                "(dynamic sign, or not supported/enabled by the current model) and cannot be "
                "added as a formal assessment item. See docs/formal_assessment.md §Supported Items.",
                400,
            )
        if weight <= 0:
            raise FormalAssessmentAdminError("weight must be greater than 0.", 400)

        next_order = len(definition.items) + 1
        item = self.definition_repo.add_item(
            assessment_id=assessment_id, lesson_id=lesson_id, display_order=next_order,
            weight=weight, is_required=is_required,
        )
        self.db.commit()
        return self._item_to_dict(item)

    def remove_item(self, assessment_id: str, item_id: int) -> None:
        if self.definition_repo.has_attempts(assessment_id):
            raise FormalAssessmentAdminError(
                "This assessment already has attempts recorded - items can no longer be added/removed.", 409
            )
        item = self.definition_repo.get_item(item_id)
        if item is None or item.assessment_id != assessment_id:
            raise FormalAssessmentAdminError("Item not found on this assessment.", 404)
        self.definition_repo.delete_item(item)
        self.db.commit()

    def list_for_course(self, course_id: str) -> list[dict]:
        return [self._to_dict(d) for d in self.definition_repo.list_for_course(course_id)]

    def list_all(self, *, page: int = 1, page_size: int = 20) -> tuple[list[dict], int]:
        rows, total = self.definition_repo.list_all(page=page, page_size=page_size)
        return [self._to_dict(d) for d in rows], total

    def get(self, assessment_id: str) -> dict:
        definition = self.definition_repo.get(assessment_id)
        if definition is None:
            raise FormalAssessmentAdminError("Assessment not found.", 404)
        return self._to_dict(definition)

    @staticmethod
    def _to_dict(definition) -> dict:
        return {
            "id": definition.id, "course_id": definition.course_id, "title": definition.title,
            "description": definition.description, "assessment_type": definition.assessment_type,
            "passing_score": definition.passing_score, "max_attempts": definition.max_attempts,
            "time_limit_seconds": definition.time_limit_seconds, "is_active": definition.is_active,
            "items": [FormalAssessmentAdminService._item_to_dict(i) for i in definition.items],
        }

    @staticmethod
    def _item_to_dict(item) -> dict:
        return {
            "id": item.id, "lesson_id": item.lesson_id, "sign": item.lesson.sign,
            "display_order": item.display_order, "weight": item.weight, "is_required": item.is_required,
        }
