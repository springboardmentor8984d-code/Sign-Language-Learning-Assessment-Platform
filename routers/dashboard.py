"""
Dashboard & Analytics (spec Module 11) — one endpoint per role.

Each is locked to its own role (or admin, where noted) via require_role, so
hitting the wrong endpoint is a 403, not just a UI that happens not to show
a link.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from models import User, UserRole
from api_schemas import APIResponse
from auth_utils import require_role
from services import dashboard_service

router = APIRouter(prefix="/api/v1/dashboard", tags=["Dashboard & Analytics"])


@router.get("/learner", response_model=APIResponse)
def learner_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.learner)),
):
    data = dashboard_service.learner_dashboard(db, current_user.id)
    return APIResponse(status="success", message="Learner dashboard.", data=data)


@router.get("/instructor", response_model=APIResponse)
def instructor_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.instructor)),
):
    data = dashboard_service.instructor_dashboard(db, current_user.id)
    return APIResponse(status="success", message="Instructor dashboard.", data=data)


@router.get("/trainer", response_model=APIResponse)
def accessibility_trainer_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.accessibility_trainer, UserRole.admin)),
):
    data = dashboard_service.accessibility_trainer_dashboard(db)
    return APIResponse(status="success", message="Accessibility trainer dashboard.", data=data)


@router.get("/admin", response_model=APIResponse)
def admin_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.admin)),
):
    data = dashboard_service.admin_dashboard(db)
    return APIResponse(status="success", message="Admin dashboard.", data=data)
