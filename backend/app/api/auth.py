from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.session import get_db
from app.schemas.auth import (
    LogoutRequest,
    PasswordChangeRequest,
    RefreshRequest,
    TokenResponse,
    UserLogin,
    UserRegister,
    UserResponse,
)
from app.services.auth_dependency import get_current_active_user, get_current_user
from app.services.auth_service import AuthError, AuthService
from app.services.rate_limiter import login_rate_limiter

router = APIRouter(tags=["auth"])


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    """
    Phase 21 (token storage strategy): the refresh token is delivered as
    an HttpOnly cookie - never readable by frontend JavaScript, never
    placed in localStorage. `Secure` is forced whenever APP_ENV is
    production (a non-HTTPS production deploy is a separate problem the
    cookie flag correctly refuses to paper over). `SameSite=Lax` is
    enough for this same-site SPA+API pairing without blocking the
    top-level navigation cases Lax still allows.

    The token is ALSO still returned in the JSON body (`TokenResponse`)
    for Phase 6/API-consumer compatibility (Swagger "try it out",
    non-browser clients, and the existing test suite) - the cookie is
    what the shipped frontend actually relies on; the body field is not
    a security downgrade for browser clients, which never read it back
    out for storage (see frontend/src/api.js).
    """
    response.set_cookie(
        key=settings.REFRESH_TOKEN_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.APP_ENV == "production",
        samesite="lax",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60,
        path="/auth",
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(key=settings.REFRESH_TOKEN_COOKIE_NAME, path="/auth")


@router.post("/auth/register", response_model=TokenResponse, status_code=201)
def register(payload: UserRegister, request: Request, response: Response, db: Session = Depends(get_db)):
    """
    Phase 5: always creates a LEARNER. `UserRegister` has no `role`
    field at all (see schemas/auth.py), so there is nothing for a
    client to submit to escalate this - not merely "validated away".
    """
    auth_service = AuthService(db)
    try:
        user = auth_service.register(payload.name, payload.email, payload.password)
    except AuthError as e:
        raise HTTPException(status_code=409, detail=str(e))
    tokens = auth_service.issue_token_pair(user, user_agent=request.headers.get("user-agent"))
    _set_refresh_cookie(response, tokens["refresh_token"])
    return TokenResponse(**tokens, user=user)


@router.post("/auth/login", response_model=TokenResponse)
def login(payload: UserLogin, request: Request, response: Response, db: Session = Depends(get_db)):
    """Phase 24: a login rate limit applies per-email BEFORE credentials
    are even checked, so repeated wrong-password attempts against one
    account are throttled regardless of source IP."""
    if login_rate_limiter.is_locked_out(payload.email):
        raise HTTPException(
            status_code=429,
            detail="Too many failed login attempts. Please wait a few minutes and try again.",
        )

    auth_service = AuthService(db)
    try:
        user = auth_service.authenticate(payload.email, payload.password)
    except AuthError as e:
        login_rate_limiter.record_failure(payload.email)
        raise HTTPException(status_code=401, detail=str(e))

    login_rate_limiter.record_success(payload.email)
    tokens = auth_service.issue_token_pair(user, user_agent=request.headers.get("user-agent"))
    _set_refresh_cookie(response, tokens["refresh_token"])
    return TokenResponse(**tokens, user=user)


@router.post("/auth/refresh", response_model=TokenResponse)
def refresh(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = None,
    db: Session = Depends(get_db),
):
    """
    Phase 8: rotates the refresh token on every use and reissues a new
    short-lived access token. If a JSON body `refresh_token` is
    explicitly provided (non-browser API consumers, Swagger's "try it
    out", automated tests), it takes priority; otherwise falls back to
    the HttpOnly cookie the shipped frontend relies on - see
    _set_refresh_cookie's docstring.

    Reuse of an already-rotated/revoked refresh token revokes every
    session for that user as a precaution (see AuthService.refresh) and
    this endpoint reports that the same way as any other invalid token
    - 401 - without revealing internal detail about *why* to the client.
    """
    raw_token = (payload.refresh_token if payload else None) or request.cookies.get(settings.REFRESH_TOKEN_COOKIE_NAME)
    if not raw_token:
        raise HTTPException(status_code=401, detail="No refresh token provided.")

    auth_service = AuthService(db)
    try:
        tokens = auth_service.refresh(raw_token, user_agent=request.headers.get("user-agent"))
    except AuthError as e:
        _clear_refresh_cookie(response)
        raise HTTPException(status_code=401, detail=str(e))

    _set_refresh_cookie(response, tokens["refresh_token"])
    decoded = auth_service.decode_token(tokens["access_token"])
    full_user = auth_service.get_user_by_id(decoded["sub"])
    return TokenResponse(**tokens, user=full_user)


@router.post("/auth/logout", status_code=204)
def logout(request: Request, response: Response, payload: LogoutRequest | None = None, db: Session = Depends(get_db)):
    """
    Phase 10: revokes this one refresh session. The access token the
    client already holds remains cryptographically valid until it
    naturally expires (up to ACCESS_TOKEN_EXPIRE_MINUTES) - this is a
    stateless-JWT property, not a bug, and is documented rather than
    silently glossed over. Refresh (and therefore any *new* access
    token) is blocked immediately.
    """
    raw_token = (payload.refresh_token if payload else None) or request.cookies.get(settings.REFRESH_TOKEN_COOKIE_NAME)
    if raw_token:
        AuthService(db).logout(raw_token)
    _clear_refresh_cookie(response)
    return None


@router.post("/auth/logout-all", status_code=204)
def logout_all(response: Response, current_user: dict = Depends(get_current_active_user), db: Session = Depends(get_db)):
    """Phase 10: revokes every refresh session for the current user
    (e.g. "log out of all devices"). Same access-token caveat as /auth/logout applies."""
    AuthService(db).logout_all(current_user["id"])
    _clear_refresh_cookie(response)
    return None


@router.get("/auth/me", response_model=UserResponse)
def get_me(current_user: dict = Depends(get_current_user)):
    return current_user


@router.post("/auth/change-password", status_code=204)
def change_password(
    payload: PasswordChangeRequest,
    current_user: dict = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """Phase 13: requires the current password, then revokes every
    existing refresh session (documented security behavior - see
    AuthService.change_password)."""
    auth_service = AuthService(db)
    try:
        auth_service.change_password(current_user["id"], payload.current_password, payload.new_password)
    except AuthError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return None
