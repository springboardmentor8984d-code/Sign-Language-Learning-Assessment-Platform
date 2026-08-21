"""
reports.py
------------
Assessment Report Generator endpoint. Requires login.

Sprint 3 / Phase 25: report data is now sourced from PostgreSQL via
ProgressService/AssessmentRepository instead of reports/attempts_log.json.
The generated PDF/Excel files themselves are still written to disk
(reports/assessment_report.pdf/.xlsx) - only their SOURCE DATA moved
into the database, not the binary files themselves (explicitly out of
scope for PostgreSQL per the sprint brief).
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services.auth_dependency import get_current_user
from app.services.progress_service import ProgressService
from app.services.report_export_service import ReportExportService

router = APIRouter()
report_export_service = ReportExportService()


@router.get("/reports/assessment")
def get_assessment_report(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    progress_service = ProgressService(db)
    report = progress_service.get_assessment_report(current_user["id"])
    if report["total_assessment_attempts"] == 0:
        raise HTTPException(status_code=404, detail="No assessment data found.")
    return report


@router.post("/reports/assessment/export")
def export_assessment_report(current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    progress_service = ProgressService(db)
    report = progress_service.get_assessment_report(current_user["id"])
    if report["total_assessment_attempts"] == 0:
        raise HTTPException(status_code=404, detail="No assessment data found.")
    paths = report_export_service.export_all(report)
    return {"success": True, "message": "Assessment report exported.", "files": paths}
