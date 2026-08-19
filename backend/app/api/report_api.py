import os
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.core.dependencies import get_current_user
from backend.app.models.user import User
from backend.app.services.report_service import ReportService
from backend.app.services.report_export_service import ReportExportService

router = APIRouter(
    prefix="/reports",
    tags=["Reports"]
)

report_service = ReportService()
export_service = ReportExportService()


@router.get("/performance")
def get_performance_report(
    student: str = Query(None, description="Optional student name override"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        report = report_service.generate_performance_report(db, current_user)
        return report
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate performance report: {str(error)}"
        )


@router.get("/export/pdf")
def export_pdf(
    student: str = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        report = report_service.generate_performance_report(db, current_user)
        pdf_bytes = export_service.generate_pdf_report(current_user.full_name, report)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=SignLearn_Report_{current_user.full_name.replace(' ', '_')}.pdf"
            }
        )
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"PDF export failed: {str(error)}"
        )


@router.get("/export/excel")
def export_excel(
    student: str = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        report = report_service.generate_performance_report(db, current_user)
        excel_bytes = export_service.generate_excel_report(current_user.full_name, report)
        return Response(
            content=excel_bytes,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f"attachment; filename=SignLearn_Report_{current_user.full_name.replace(' ', '_')}.xlsx"
            }
        )
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Excel export failed: {str(error)}"
        )

