from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_user
from app.database.session import get_db
from app.models.user import ROLE_DISPLAY_NAMES, User
from app.schemas.auth import AdminRegisterRequest, LoginRequest, RegisterRequest, TokenResponse, UserOut
from app.services.auth.auth_service import (
    AuthService,
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
    InvalidRoleError,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])
auth_service = AuthService()


@router.get("/roles", summary="Available self-service roles for registration")
async def list_roles() -> dict:
    return {"roles": [{"value": value, "label": label} for value, label in ROLE_DISPLAY_NAMES.items()]}


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """
    Registers a new account for any of the four platform roles (Learner,
    Instructor, Accessibility Trainer, Admin) -- simple by design, no
    secret-key gate. `payload.role` defaults to "learner" if omitted.
    """
    try:
        user = auth_service.register(db, payload.full_name, payload.email, payload.password, payload.role)
    except EmailAlreadyRegisteredError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    except InvalidRoleError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    token = auth_service.issue_token(user)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Works for any role -- the returned `user.role` tells the frontend
    which dashboard/UI to show. Backend authorization for role-restricted
    endpoints is enforced independently via `require_roles`, not by which
    login endpoint was used. Invalid credentials always return a clean
    401 with a specific message -- never a raw server error."""
    try:
        user = auth_service.authenticate(db, payload.email, payload.password)
    except InvalidCredentialsError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    token = auth_service.issue_token(user)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
async def me(current_user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(current_user)


# ---------------------------------------------------------------------- #
# Dedicated admin-registration route -- kept for any existing frontend
# links pointing at it; identical to POST /register with role="admin".
# ---------------------------------------------------------------------- #
@router.post(
    "/admin/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Admin"],
)
async def register_admin(payload: AdminRegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    try:
        user = auth_service.register_admin(db, payload.full_name, payload.email, payload.password)
    except EmailAlreadyRegisteredError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc

    token = auth_service.issue_token(user)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))
