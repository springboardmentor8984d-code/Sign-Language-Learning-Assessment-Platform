"""Shared FastAPI dependencies: DB session + current-user resolution."""

from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.database.session import get_db
from app.models.user import (
    ROLE_ACCESSIBILITY_TRAINER,
    ROLE_ADMIN,
    ROLE_DISPLAY_NAMES,
    ROLE_INSTRUCTOR,
    STAFF_ROLES,
    User,
)

_bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing authentication token."
        )

    payload = decode_access_token(credentials.credentials)
    if payload is None or "sub" not in payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token."
        )

    user = db.query(User).filter(User.id == payload["sub"]).first()
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive.")

    return user


def require_roles(*allowed_roles: str):
    """
    Generic role-enforcement dependency factory.

    This is a BACKEND check, independent of anything the frontend does --
    a JWT that authenticates fine but belongs to a role not in
    `allowed_roles` is rejected here with 403, regardless of which UI
    routes the frontend happens to expose. Frontend route guards are a UX
    nicety only; this is the actual security boundary.

    Usage: `current_user: User = Depends(require_roles(ROLE_ADMIN, ROLE_INSTRUCTOR))`
    """

    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            allowed_display = ", ".join(ROLE_DISPLAY_NAMES.get(r, r) for r in allowed_roles)
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"This action requires one of the following roles: {allowed_display}.",
            )
        return current_user

    return dependency


# Common shortcuts, built on top of require_roles() above.
get_current_admin = require_roles(ROLE_ADMIN)
get_current_instructor = require_roles(ROLE_INSTRUCTOR, ROLE_ADMIN)
get_current_accessibility_trainer = require_roles(ROLE_ACCESSIBILITY_TRAINER, ROLE_ADMIN)
get_current_staff = require_roles(*STAFF_ROLES)
