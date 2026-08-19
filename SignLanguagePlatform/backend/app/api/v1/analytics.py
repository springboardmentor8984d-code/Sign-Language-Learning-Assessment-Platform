from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.analytics import AnalyticsSummary
from app.services.analytics.analytics_service import AnalyticsService
from app.services.analytics.practice_review_service import PracticeReviewService
from app.services.analytics.recommendation_service import RecommendationService

router = APIRouter(prefix="/api/v1/analytics", tags=["Analytics"])
analytics_service = AnalyticsService()
practice_review_service = PracticeReviewService()
recommendation_service = RecommendationService()


@router.get("/summary", response_model=AnalyticsSummary)
async def get_analytics_summary(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> AnalyticsSummary:
    summary = analytics_service.get_summary(db, current_user.id)
    return AnalyticsSummary(**summary)


@router.get("/practice-review", summary="Post-session Practice Review payload")
async def get_practice_review(
    session_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """
    Returns the Practice Review screen data: overall score, correct/
    incorrect counts, confidence trend across attempts, most common
    mistakes, gesture-specific feedback, weakest gestures, and
    recommended-next gestures -- all derived from real `attempts` rows
    (optionally scoped to one `session_id`).
    """
    return practice_review_service.get_review(db, current_user.id, session_id=session_id)


@router.get("/recommendations", summary="Personalized 'Recommended for You' list")
async def get_recommendations(
    top_n: int = 5,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """
    User-specific gesture recommendations, computed from this user's own
    `attempts` + `assessment_answers` history only (see
    RecommendationService docstring for the full weighted formula). Two
    different users will get different recommendations unless their
    underlying performance data happens to be identical.
    """
    recommendations = recommendation_service.get_recommendations(db, current_user.id, top_n=top_n)
    return {"recommendations": recommendations}
