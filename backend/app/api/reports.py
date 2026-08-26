import tempfile
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

from app.reports.report_service import get_report_service
from app.schemas.report import ReportResponse

router = APIRouter()

_EXPORT_CONFIG = {
    "json": ("application/json", "json"),
    "pdf": ("application/pdf", "pdf"),
    "csv": ("text/csv", "csv"),
    "excel": (
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "xlsx",
    ),
}


@router.get("/reports/{student_id}", response_model=ReportResponse)
def get_report(student_id: str):
    """
    Task 2 deliverable: total attempts, correct vs incorrect, overall
    score, gesture-wise performance, most difficult gestures, average
    confidence, average response time, and improvement across attempts.
    """
    return get_report_service().generate_report(student_id)


@router.get("/reports/{student_id}/export")
def export_report(
    student_id: str,
    format: str = Query(default="json", pattern="^(json|pdf|excel|csv)$"),
):
    """
    Downloads the report as a file. `format` is one of json (mandatory),
    pdf or excel (bonus - require reportlab / openpyxl respectively;
    returns a clear error if the optional dependency isn't installed
    rather than a raw exception).
    """
    content_type, extension = _EXPORT_CONFIG[format]
    output_path = Path(tempfile.mkdtemp()) / f"assessment_report_{student_id}.{extension}"

    report_service = get_report_service()
    try:
        if format == "json":
            report_service.export_json(student_id, output_path)
        elif format == "pdf":
            report_service.export_pdf(student_id, output_path)
        elif format == "csv":
            report_service.export_csv(student_id, output_path)
        else:
            report_service.export_excel(student_id, output_path)
    except RuntimeError as e:
        # Raised by export_pdf()/export_excel() when the optional
        # dependency isn't installed - a configuration issue, not a
        # bug in the report itself.
        raise HTTPException(status_code=501, detail=str(e))

    return FileResponse(
        path=output_path,
        media_type=content_type,
        filename=output_path.name,
    )
"""
Reports & Progress API
Reports:
  GET /api/reports/student/{student_id}            — Student Performance Report (JSON)
  GET /api/reports/session/{session_id}            — Session Report (JSON)
  GET /api/reports/student/{student_id}/export/csv — Download all attempts as CSV
  GET /api/reports/student/{student_id}/export/pdf — Download Performance Report as PDF

Progress:
  GET /api/progress/{student_id}                   — Cross-session overview
  GET /api/progress/{student_id}/summary/{session_id} — Progress summary for one session
  GET /api/progress/{student_id}/alphabet-trends   — Per-letter accuracy over time
"""

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
import io

from sqlalchemy.orm import Session

from database import get_db
from services.report_service   import ReportService
from services.progress_service import ProgressService

router   = APIRouter()
reports  = ReportService()
progress = ProgressService()


# ── Reports ───────────────────────────────────────────────────────────────────

@router.get("/reports/student/{student_id}")
def student_performance_report(student_id: str, db: Session = Depends(get_db)):
    return reports.get_student_performance_report(db, student_id)


@router.get("/reports/session/{session_id}")
def session_report(session_id: str, db: Session = Depends(get_db)):
    return reports.get_session_report(db, session_id)


@router.get("/reports/student/{student_id}/export/csv")
def export_csv(student_id: str, db: Session = Depends(get_db)):
    csv_bytes = reports.export_student_csv(db, student_id)
    filename  = f"student_{student_id}_report.csv"
    return StreamingResponse(
        io.BytesIO(csv_bytes),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/reports/session/{session_id}/export/csv")
def export_session_csv(session_id: str, db: Session = Depends(get_db)):
    csv_bytes = reports.export_session_csv(db, session_id)
    filename  = f"session_{session_id}.csv"
    return StreamingResponse(
        io.BytesIO(csv_bytes),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/reports/student/{student_id}/export/pdf")
def export_pdf(student_id: str, db: Session = Depends(get_db)):
    try:
        pdf_bytes = reports.export_student_pdf(db, student_id)
        filename  = f"student_{student_id}_report.pdf"
        return StreamingResponse(
            io.BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except RuntimeError as e:
        return {"success": False, "message": str(e), "data": None}


# ── Progress ──────────────────────────────────────────────────────────────────

@router.get("/progress/{student_id}")
def progress_overview(student_id: str, db: Session = Depends(get_db)):
    return progress.get_progress_overview(db, student_id)


@router.get("/progress/{student_id}/summary/{session_id}")
def session_progress_summary(
    student_id: str, session_id: str, db: Session = Depends(get_db)
):
    return progress.get_session_progress_summary(db, student_id, session_id)


@router.get("/progress/{student_id}/alphabet-trends")
def alphabet_trends(student_id: str, db: Session = Depends(get_db)):
    return progress.get_alphabet_trends(db, student_id)

@router.get("/reports/student/{student_id}/export/excel")
def export_excel(student_id: str, db: Session = Depends(get_db)):
    try:
        excel_bytes = reports.export_student_excel(db, student_id)
        filename    = f"student_{student_id}_report.xlsx"
        return StreamingResponse(
            io.BytesIO(excel_bytes),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except RuntimeError as e:
        return {"success": False, "message": str(e), "data": None}
