"""
backend/app/schemas.py
"""

from datetime import datetime
from typing import List
from pydantic import BaseModel


class RegisterRequest(BaseModel):
    username: str
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: int
    username: str
    role: str
    created_at: datetime

    class Config:
        from_attributes = True


class LogAttemptRequest(BaseModel):
    course: str       # "asl_alphabet" | "wlasl_words"
    item: str          # e.g. "A" or "bowling"
    predicted: str
    correct: bool
    confidence: float


class CourseProgress(BaseModel):
    course: str
    total_items: int
    items_correct: List[str]
    items_remaining: List[str]
    percent_complete: float
    is_complete: bool
    total_attempts: int


class CertificateResponse(BaseModel):
    certificate_uid: str
    course: str
    issued_at: datetime
    download_url: str

    class Config:
        from_attributes = True


class AdminUserSummary(BaseModel):
    id: int
    username: str
    role: str
    created_at: datetime
    total_attempts: int
    asl_percent_complete: float
    wlasl_percent_complete: float
    certificates_earned: int
