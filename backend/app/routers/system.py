from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.dependencies import get_current_user, require_roles
from app.models.user import User, UserRole
from app.models.certification import Certification, Notification, Recommendation
from app.models.progress import Progress, ProgressStatus
from app.schemas.schemas import CertificationOut, NotificationOut, RecommendationOut, LearningPerformanceScore
from app.services.scoring_engine import ScoringEngine
from app.services.recommendation_engine import RecommendationEngine
from app.services.report_service import ReportService
from app.services.analytics_service import AnalyticsService

router = APIRouter(tags=["System Services"])

# Score & Performance
@router.get("/progress/score", response_model=LearningPerformanceScore)
def get_my_score(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return ScoringEngine.calculate_score(db, current_user.id)

# Recommendations
@router.get("/recommendations", response_model=List[RecommendationOut])
def get_recommendations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return RecommendationEngine.generate_recommendations(db, current_user.id)

# Certifications
@router.get("/certifications", response_model=List[CertificationOut])
def get_certifications(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Certification).filter(Certification.user_id == current_user.id).all()

# Notifications
@router.get("/notifications", response_model=List[NotificationOut])
def get_notifications(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Notification).filter(Notification.user_id == current_user.id).order_by(Notification.created_at.desc()).all()

# Reports Export
@router.get("/reports/export-excel")
def export_excel(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    excel_bytes = ReportService.generate_excel_report(db, current_user.id)
    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename=SLLAP_Report_User_{current_user.id}.xlsx"}
    )

# Role Dashboards
@router.get("/dashboards/learner")
def learner_dashboard(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return AnalyticsService.get_learner_dashboard(db, current_user.id)

@router.get("/instructor/dashboard")
def instructor_dashboard(current_user: User = Depends(require_roles([UserRole.INSTRUCTOR, UserRole.ADMINISTRATOR])), db: Session = Depends(get_db)):
    return AnalyticsService.get_instructor_dashboard(db)

@router.get("/trainer/dashboard")
def trainer_dashboard(current_user: User = Depends(require_roles([UserRole.ACCESSIBILITY_TRAINER, UserRole.ADMINISTRATOR])), db: Session = Depends(get_db)):
    return AnalyticsService.get_trainer_dashboard(db)

@router.get("/admin/dashboard")
def admin_dashboard(current_user: User = Depends(require_roles([UserRole.ADMINISTRATOR])), db: Session = Depends(get_db)):
    return AnalyticsService.get_admin_dashboard(db)
