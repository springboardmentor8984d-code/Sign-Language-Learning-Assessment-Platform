"""
analytics.py (API router)
----------------------------
Sprint 6 / Phase 23-24: learner-facing analytics endpoints. Every
route here is scoped to `current_user["id"]` from the verified JWT -
never a `user_id` accepted from the client (Phase 24's explicit
warning) - so there is no object-level authorization to bypass here by
construction, the same pattern Sprint 4 established for
/progress/dashboard, /profile, etc.

One structured `/analytics/me/overview` endpoint covers the common
dashboard case in a single call (Phase 23: "do not create redundant
endpoints if one structured endpoint is cleaner"); the narrower
endpoints below exist for callers that only need one slice (e.g. a
dedicated per-sign table view) without paying for the rest.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services.analytics_service import AnalyticsService
from app.services.auth_dependency import get_current_active_user

router = APIRouter(prefix="/analytics", tags=["analytics"])
# Separate router with NO prefix - /recommendations/me must not become
# /analytics/recommendations/me just because it's implemented alongside
# the analytics endpoints (a real bug caught by
# tests/test_analytics_api.py::test_recommendations_endpoint_cold_start
# during development - the route path is a documented API contract,
# not an implementation detail of which module defines it).
recommendations_router = APIRouter(tags=["analytics"])


@router.get("/me/overview")
def get_my_overview(current_user: dict = Depends(get_current_active_user), db: Session = Depends(get_db)):
    return AnalyticsService(db).get_overview(current_user["id"])


@router.get("/me/signs")
def get_my_signs(current_user: dict = Depends(get_current_active_user), db: Session = Depends(get_db)):
    return AnalyticsService(db).get_sign_metrics(current_user["id"])


@router.get("/me/trends")
def get_my_trends(
    window: str = Query("30d", pattern="^(7d|30d|all)$"),
    current_user: dict = Depends(get_current_active_user), db: Session = Depends(get_db),
):
    return AnalyticsService(db).get_trend(current_user["id"], window=window)


@router.get("/me/errors")
def get_my_errors(current_user: dict = Depends(get_current_active_user), db: Session = Depends(get_db)):
    return AnalyticsService(db).get_error_patterns(current_user["id"])


@router.get("/me/confusions")
def get_my_confusions(current_user: dict = Depends(get_current_active_user), db: Session = Depends(get_db)):
    return AnalyticsService(db).get_confusions(current_user["id"])


@router.get("/me/learning-velocity")
def get_my_learning_velocity(current_user: dict = Depends(get_current_active_user), db: Session = Depends(get_db)):
    return AnalyticsService(db).get_learning_velocity(current_user["id"])


@router.get("/me/performance-score")
def get_my_performance_score(current_user: dict = Depends(get_current_active_user), db: Session = Depends(get_db)):
    return AnalyticsService(db).get_performance_score(current_user["id"])


@router.get("/me/mastery")
def get_my_mastery(current_user: dict = Depends(get_current_active_user), db: Session = Depends(get_db)):
    return AnalyticsService(db).get_mastery_overview(current_user["id"])


@recommendations_router.get("/recommendations/me")
def get_my_recommendations(current_user: dict = Depends(get_current_active_user), db: Session = Depends(get_db)):
    return AnalyticsService(db).get_recommendations(current_user["id"])
