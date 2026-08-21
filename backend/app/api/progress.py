from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.services.auth_dependency import get_current_user
from app.services.progress_service import ProgressService

router = APIRouter()


@router.get("/progress/dashboard")
def get_dashboard(recent_limit: int = 10, current_user: dict = Depends(get_current_user),
                   db: Session = Depends(get_db)) -> dict:
    return ProgressService(db).get_dashboard(current_user["id"], recent_limit=recent_limit)
