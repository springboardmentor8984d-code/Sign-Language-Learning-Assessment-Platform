from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.models.user import ALL_ROLES, ROLE_LEARNER


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    role: str = Field(default=ROLE_LEARNER)

    @field_validator("role")
    @classmethod
    def validate_role(cls, value: str) -> str:
        if value not in ALL_ROLES:
            raise ValueError(f"role must be one of {ALL_ROLES}")
        return value


# Kept as a distinct request type for the dedicated admin-register route
# (same fields as RegisterRequest, role is fixed server-side to "admin"
# regardless of what's sent -- see auth_service.register_admin()).
class AdminRegisterRequest(RegisterRequest):
    pass


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: str
    full_name: str
    email: EmailStr
    role: str
    role_display: str = ""
    created_at: datetime

    class Config:
        from_attributes = True

    @classmethod
    def model_validate(cls, obj, **kwargs):
        from app.models.user import ROLE_DISPLAY_NAMES

        instance = super().model_validate(obj, **kwargs)
        instance.role_display = ROLE_DISPLAY_NAMES.get(instance.role, instance.role.title())
        return instance


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
