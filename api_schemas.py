from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator
from typing import Optional, List, Dict, Any

from models import UserRole, CourseCategory


# --- Standardized JSON Response Format (unchanged from the original) ---
class APIResponse(BaseModel):
    status: str
    message: str
    data: Optional[Dict[str, Any]] = None


# --- Assessment Request Validator (unchanged from the original) ---
class AssessmentResult(BaseModel):
    expected_gesture: str
    predicted_gesture: str
    is_correct: bool
    confidence: float
    time_taken_ms: float
    feedback: List[str]


# --- Auth / User schemas (new) ---
class UserCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=8, description="Minimum 8 characters.")
    role: UserRole = UserRole.learner


class UserOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    role: UserRole

    model_config = ConfigDict(from_attributes=True)  # lets us return a SQLAlchemy User object directly


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Course / Lesson / Enrollment schemas (new) ---
ALPHABET_SET = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ")


def _validate_letters(value: str) -> str:
    letters = [l.strip().upper() for l in value.split(",") if l.strip()]
    invalid = [l for l in letters if l not in ALPHABET_SET]
    if invalid:
        raise ValueError(f"Unsupported letters: {invalid}. Only A-Z fingerspelling is trained today.")
    if not letters:
        raise ValueError("target_letters can't be empty.")
    return ",".join(letters)


class LessonCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=150)
    description: str = ""
    order_index: int = 0
    target_letters: str = Field(..., description="Comma-separated letters this lesson covers, e.g. 'A,B,C'")

    @field_validator("target_letters")
    @classmethod
    def _check_and_normalize_letters(cls, value: str) -> str:
        return _validate_letters(value)  # runs automatically on parse -> bad input is a 422, not a 500


class LessonOut(BaseModel):
    id: int
    title: str
    description: str
    order_index: int
    target_letters: str

    model_config = ConfigDict(from_attributes=True)


class CourseCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=150)
    description: str = ""
    category: CourseCategory


class CourseOut(BaseModel):
    id: int
    title: str
    description: str
    category: CourseCategory
    created_by: int
    is_published: bool
    lessons: List[LessonOut] = []

    model_config = ConfigDict(from_attributes=True)


class LessonProgressOut(BaseModel):
    lesson_id: int
    title: str
    target_letters: List[str]
    mastered_letters: List[str]
    percent_complete: float


class CourseProgressOut(BaseModel):
    course: CourseOut
    enrolled_at: str
    lessons: List[LessonProgressOut]
    overall_percent_complete: float


class CertificateOut(BaseModel):
    id: int
    course_id: int
    score_percent: float
    issued_at: str


class AssessmentScoreOut(BaseModel):
    course_id: int
    course_title: str
    letters: List[Dict[str, Any]]
    overall_score_percent: float
    passed: bool
    threshold_percent: float
    certificate_issued: bool
