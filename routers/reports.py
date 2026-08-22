"""
Reports & Export System (spec Module 13).

scripts/report_generator.py could already produce JSON/Excel/PDF reports —
it just had no way to be triggered except running it by hand against a flat
file. This exposes the same logic (via services/report_service.py) as a
real, authenticated endpoint that reads from the database.
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from database import get_db
from models import User
from auth_utils import get_current_user
from services import report_service

router = APIRouter(prefix="/api/v1/reports", tags=["Reports & Export"])

_MEDIA_TYPES = {
    "json": "application/json",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pdf": "application/pdf",
}


@router.get("/me")
def download_my_report(
    format: str = "json",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generates a fresh performance report for the logged-in user.
    ?format=json | xlsx | pdf"""
    fmt = format.lower()
    if fmt not in _MEDIA_TYPES:
        raise HTTPException(status_code=400, detail="format must be one of: json, xlsx, pdf")

    try:
        path = report_service.generate_report_file(db, current_user.id, fmt)
    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="No assessment attempts yet — practice a few signs first, then request a report.",
        )

    filename = f"my_sign_language_report.{fmt}"
    return FileResponse(path, media_type=_MEDIA_TYPES[fmt], filename=filename)
