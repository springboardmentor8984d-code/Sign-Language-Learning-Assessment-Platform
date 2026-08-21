import re
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from app.database.models import UserRole

_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class UserRegister(BaseModel):
    """
    Phase 5: deliberately has NO `role` field. Public registration can
    never submit a role - not "validated to reject administrator", but
    structurally impossible, since there's no attribute for a client to
    set in the first place. This is the strongest defense against the
    mass-assignment role-escalation vulnerability Phase 30 tests for.
    """
    name: str = Field(..., min_length=1)
    email: str
    password: str = Field(..., min_length=8)

    @field_validator("email")
    @classmethod
    def validate_email(cls, v):
        if not _EMAIL_PATTERN.match(v):
            raise ValueError("Invalid email format")
        return v.lower()

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, v):
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")
        if not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one letter and one number")
        return v


class UserLogin(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    id: str
    name: str
    email: str
    role: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):
    """Phase 6: structured token response with both tokens - matches
    the sprint brief's example shape exactly."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class RefreshRequest(BaseModel):
    """Optional: the shipped frontend never sends this - it relies on the
    HttpOnly cookie (see api/auth.py). Kept for non-browser API
    consumers and Swagger's "try it out"."""
    refresh_token: str | None = None


class LogoutRequest(BaseModel):
    """Optional for the same reason as RefreshRequest."""
    refresh_token: str | None = None


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8)

    @field_validator("new_password")
    @classmethod
    def validate_new_password_strength(cls, v):
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters long")
        if not any(c.isalpha() for c in v) or not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one letter and one number")
        return v


# ---- Profile management (Phase 12) ----

class ProfileResponse(BaseModel):
    user_id: str
    preferred_language: str
    learning_level: str | None
    learning_goals: str | None


class ProfileUpdateRequest(BaseModel):
    """
    Phase 12: explicit allow-list schema. Only these three fields exist
    on this model at all, so `role`, `password_hash`, `is_active`, and
    any administrator flag can never be set via PATCH /profile - the
    same "no attribute to bind to" defense used for UserRegister.
    """
    preferred_language: str | None = Field(default=None, max_length=20)
    learning_level: str | None = Field(default=None, max_length=50)
    learning_goals: str | None = Field(default=None, max_length=2000)


# ---- Admin user management (Phase 15) ----

class AdminUserSummary(BaseModel):
    id: str
    name: str
    email: str
    role: str
    is_active: bool
    created_at: datetime


class AdminUserListResponse(BaseModel):
    users: list[AdminUserSummary]
    page: int
    page_size: int
    total: int


class AdminRoleUpdateRequest(BaseModel):
    role: UserRole


class AdminStatusUpdateRequest(BaseModel):
    is_active: bool


# ---- Instructor/Trainer assignments (Phase 17-18) ----

class AssignmentCreateRequest(BaseModel):
    staff_user_id: str
    learner_user_id: str
