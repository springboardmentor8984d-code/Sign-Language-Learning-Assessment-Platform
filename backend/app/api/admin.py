from fastapi import APIRouter, Depends

from backend.app.core.roles import require_role
from backend.app.models.user import User

router = APIRouter(
    prefix="/admin",
    tags=["Admin"]
)


@router.get("/dashboard")
def admin_dashboard(
    current_user: User = Depends(
        require_role("ADMIN")
    )
):

    return {
        "message": "Welcome Admin!",
        "user": current_user.full_name
    }