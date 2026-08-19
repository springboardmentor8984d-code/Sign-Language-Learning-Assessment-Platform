"""
Admin dashboard endpoints. Every route here requires `get_current_admin`
-- a learner's valid JWT is rejected with 403 by the dependency itself,
independent of anything the frontend does (mentor requirement: "Frontend
route protection alone is NOT enough").
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_admin
from app.database.session import get_db
from app.models.user import User
from app.services.analytics.admin_analytics_service import AdminAnalyticsService

router = APIRouter(prefix="/api/v1/admin", tags=["Admin"])
admin_analytics_service = AdminAnalyticsService()


@router.get("/overview")
async def get_overview(
    admin: User = Depends(get_current_admin), db: Session = Depends(get_db)
) -> dict:
    """Total users, active users, assessments, average accuracy,
    certificates issued -- all computed from real DB rows."""
    return admin_analytics_service.get_overview(db)


@router.get("/users")
async def get_user_performance(
    search: Optional[str] = Query(default=None),
    admin: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> list[dict]:
    return admin_analytics_service.get_user_performance(db, search=search)


@router.get("/charts")
async def get_charts(
    admin: User = Depends(get_current_admin), db: Session = Depends(get_db)
) -> dict:
    return admin_analytics_service.get_charts(db)
