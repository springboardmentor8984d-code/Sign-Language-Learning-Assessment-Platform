from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.services.reports.report_service import ReportService

router = APIRouter(prefix="/api/v1/reports", tags=["Reports"])
report_service = ReportService()


@router.get("/assessment-report/data", summary="Structured assessment report as JSON (not a download)")
async def get_assessment_report_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    """
    Same structured report used for the downloadable JSON report
    (`GET /api/v1/reports/assessment_json`), returned directly as a JSON
    body for the frontend Reports page / Practice Review screen to render
    without triggering a file download.
    """
    return report_service.generate_assessment_report(db, current_user.id)


@router.get("/{fmt}")
async def download_report(
    fmt: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    data, filename, media_type = report_service.generate(
        db=db, user_id=current_user.id, user_name=current_user.full_name, fmt=fmt
    )
    return Response(
        content=data,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
