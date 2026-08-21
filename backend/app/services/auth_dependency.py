"""
auth_dependency.py
---------------------
Sprint 4 / Phases 3, 17-18: FastAPI security dependencies. Every
protected route depends on one of these instead of writing its own
`if current_user["role"] == "..."` check inline - see Phase 2's
explicit instruction not to scatter role checks across dozens of
routes.

    Depends(get_current_user)                                  -> any logged-in user
    Depends(get_current_active_user)                            -> logged-in AND is_active
    Depends(require_role(UserRole.ADMINISTRATOR))                -> exactly one role
    Depends(require_any_role(UserRole.INSTRUCTOR, ...))          -> any of several roles
    Depends(require_staff_access_to_learner("learner_id"))       -> object-level staff->learner check

Sprint 3: looks the user up via AuthService/UserRepository against
PostgreSQL, through the same request-scoped `db: Session` every other
route gets from get_db().
"""

from fastapi import Depends, HTTPException, Path
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database.models import UserRole
from app.database.session import get_db
from app.repositories.assignment_repository import AssignmentRepository
from app.services.auth_service import AuthError, AuthService

# Sprint 4 / Phase 28: a real FastAPI security scheme (rather than a bare
# `Header(...)` parameter) so Swagger/OpenAPI renders an "Authorize"
# button and marks every dependent route with a lock icon, and so a
# developer can authenticate directly from /docs. `auto_error=False` so
# this dependency function - not FastAPI's default handler - controls
# the exact 401 message/shape returned when no token is present.
_bearer_scheme = HTTPBearer(auto_error=False, description="Paste an access token obtained from POST /auth/login or /auth/register.")


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> dict:
    """Authentication only: valid bearer token -> the user it belongs to.
    Does NOT check is_active (see get_current_active_user) - kept
    separate so a route could, in principle, need "is this a real,
    logged-in identity" without the active check, though in practice
    almost every route should depend on get_current_active_user instead."""
    if credentials is None or not credentials.credentials:
        raise HTTPException(status_code=401, detail="Not authenticated. Include an Authorization: Bearer <token> header.")

    token = credentials.credentials
    auth_service = AuthService(db)
    try:
        payload = auth_service.decode_token(token)
    except AuthError as e:
        raise HTTPException(status_code=401, detail=str(e))

    user = auth_service.get_user_by_id(payload["sub"])
    if user is None:
        raise HTTPException(status_code=401, detail="User no longer exists.")
    return user


def get_current_active_user(current_user: dict = Depends(get_current_user)) -> dict:
    """Phase 14: a deactivated account must not be able to use an
    already-issued, not-yet-expired access token either - this is
    checked on every request, not just at login/refresh time."""
    if not current_user.get("is_active", True):
        raise HTTPException(status_code=403, detail="This account has been deactivated.")
    return current_user


def require_role(role: UserRole):
    """Dependency factory: the current user must have exactly this role."""

    def _dependency(current_user: dict = Depends(get_current_active_user)) -> dict:
        if current_user["role"] != role.value:
            raise HTTPException(status_code=403, detail="You do not have permission to access this resource.")
        return current_user

    return _dependency


def require_any_role(*roles: UserRole):
    """Dependency factory: the current user must have one of these roles."""
    allowed = {r.value for r in roles}

    def _dependency(current_user: dict = Depends(get_current_active_user)) -> dict:
        if current_user["role"] not in allowed:
            raise HTTPException(status_code=403, detail="You do not have permission to access this resource.")
        return current_user

    return _dependency


def require_staff_access_to_learner(
    learner_id: str = Path(...),
    current_user: dict = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> dict:
    """
    Phase 16-18 object-level authorization for Instructor/Accessibility
    Trainer routes that take a `{learner_id}` path parameter: being an
    instructor is not enough to view an arbitrary learner's data - the
    current staff user must have an active StaffLearnerAssignment row
    for that specific learner. Administrators bypass the assignment
    check (platform-wide access, Phase 15), everyone else is denied
    with 403 (authenticated, but not authorized for this specific
    object) rather than a role check alone.

    Every route using this dependency must name its path parameter
    exactly `learner_id` - FastAPI matches dependency parameters to
    path parameters by name.
    """
    if current_user["role"] == UserRole.administrator.value:
        return current_user
    if current_user["role"] not in (UserRole.instructor.value, UserRole.accessibility_trainer.value):
        raise HTTPException(status_code=403, detail="You do not have permission to access this resource.")
    if not AssignmentRepository(db).is_assigned(current_user["id"], learner_id):
        raise HTTPException(status_code=403, detail="You are not assigned to this learner.")
    return current_user
