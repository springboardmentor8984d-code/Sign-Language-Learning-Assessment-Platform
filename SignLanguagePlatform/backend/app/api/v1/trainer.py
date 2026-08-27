"""
Accessibility Trainer-facing endpoints: dashboard overview, learner list +
individual learner profile (practice history, weak signs, assessment
performance), guidance notes, and recommended-practice lookups.

Every route requires the `accessibility_trainer` OR `admin` role (see
`get_current_accessibility_trainer` in deps.py) -- backend-enforced,
independent of the frontend.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_accessibility_trainer
from app.database.session import get_db
from app.models.user import User
from app.schemas.course_content import AddTrainerNoteRequest
from app.services.analytics.admin_analytics_service import AdminAnalyticsService
from app.services.analytics.recommendation_service import RecommendationService
from app.services.analytics.trainer_analytics_service import (
    LearnerNotFoundError,
    TrainerAnalyticsService,
    TrainerNoteService,
)

router = APIRouter(prefix="/api/v1/trainer", tags=["Accessibility Trainer"])
trainer_analytics = TrainerAnalyticsService()
trainer_notes = TrainerNoteService()
recommendation_service = RecommendationService()
admin_analytics_service = AdminAnalyticsService()  # reused read-only for the learner list


@router.get("/overview")
async def get_overview(
    current_user: User = Depends(get_current_accessibility_trainer), db: Session = Depends(get_db)
) -> dict:
    overview = trainer_analytics.get_overview(db)
    overview["weak_skill_areas"] = trainer_analytics.get_weak_skill_areas(db)
    overview["recent_assessment_results"] = trainer_analytics.get_recent_assessment_results(db)
    overview["improvement_trends"] = trainer_analytics.get_improvement_trends(db)
    return overview


@router.get("/learners")
async def list_learners(
    search: str | None = None,
    current_user: User = Depends(get_current_accessibility_trainer),
    db: Session = Depends(get_db),
) -> list[dict]:
    return admin_analytics_service.get_user_performance(db, search=search)


@router.get("/learners/{learner_id}")
async def get_learner_profile(
    learner_id: str,
    current_user: User = Depends(get_current_accessibility_trainer),
    db: Session = Depends(get_db),
) -> dict:
    try:
        profile = trainer_analytics.get_learner_profile(db, learner_id)
    except LearnerNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    profile["recommendations"] = recommendation_service.get_recommendations(db, learner_id, top_n=5)
    profile["notes"] = [
        {
            "id": n.id,
            "author_name": n.author_name,
            "message": n.message,
            "created_at": n.created_at.isoformat(),
        }
        for n in trainer_notes.list_notes(db, learner_id)
    ]
    return profile


@router.post("/learners/{learner_id}/notes")
async def add_learner_note(
    learner_id: str,
    payload: AddTrainerNoteRequest,
    current_user: User = Depends(get_current_accessibility_trainer),
    db: Session = Depends(get_db),
) -> dict:
    note = trainer_notes.add_note(db, learner_id, current_user, payload.message)
    return {
        "id": note.id,
        "author_name": note.author_name,
        "message": note.message,
        "created_at": note.created_at.isoformat(),
    }
