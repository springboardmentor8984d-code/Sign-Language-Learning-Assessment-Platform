from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.user import UserRole, LearningLevel
from app.models.course import CourseCategoryEnum, DifficultyLevel
from app.models.assessment import AssessmentStatus
from app.models.progress import ProgressStatus
from app.models.certification import CertificationLevel, CertificationStatus, NotificationType

# Auth & User
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"

class TokenPayload(BaseModel):
    sub: Optional[str] = None
    role: Optional[str] = None

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6)
    full_name: str
    role: Optional[UserRole] = UserRole.LEARNER

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: UserRole
    is_active: bool
    avatar_url: Optional[str] = None
    created_at: datetime
    class Config:
        from_attributes = True

class LearnerProfileOut(BaseModel):
    id: int
    user_id: int
    learning_level: LearningLevel
    preferred_language: str
    streak_days: int
    last_practice_date: Optional[datetime]
    total_practice_minutes: int
    overall_performance_score: float
    bio: Optional[str]
    accessibility_needs: Optional[str]
    class Config:
        from_attributes = True

class LearnerProfileUpdate(BaseModel):
    learning_level: Optional[LearningLevel] = None
    preferred_language: Optional[str] = None
    bio: Optional[str] = None
    accessibility_needs: Optional[str] = None

# Course, Module, Lesson, Sign
class SignOut(BaseModel):
    id: int
    lesson_id: Optional[int]
    name: str
    category: str
    description: str
    hand_shape_guide: str
    motion_guide: str
    position_guide: str
    timing_guide: Optional[str]
    difficulty: DifficultyLevel
    video_url: Optional[str]
    image_url: Optional[str]
    order_index: int
    reference_landmarks: Optional[Dict[str, Any]] = None
    class Config:
        from_attributes = True

class LessonOut(BaseModel):
    id: int
    module_id: int
    title: str
    description: Optional[str]
    duration_minutes: int
    order_index: int
    signs: List[SignOut] = []
    class Config:
        from_attributes = True

class ModuleOut(BaseModel):
    id: int
    course_id: int
    title: str
    description: Optional[str]
    order_index: int
    lessons: List[LessonOut] = []
    class Config:
        from_attributes = True

class CourseOut(BaseModel):
    id: int
    title: str
    slug: str
    description: str
    category: CourseCategoryEnum
    level: DifficultyLevel
    estimated_hours: float
    icon: str
    thumbnail_url: Optional[str]
    modules: List[ModuleOut] = []
    class Config:
        from_attributes = True

# Practice & AI Assessment
class LandmarkPoint(BaseModel):
    x: float
    y: float
    z: float = 0.0

class GestureFrameInput(BaseModel):
    sign_id: int
    landmarks: List[LandmarkPoint]
    timestamp_ms: Optional[int] = None
    bounding_box: Optional[Dict[str, float]] = None

class PracticeAttemptCreate(BaseModel):
    session_id: Optional[int] = None
    sign_id: int
    captured_landmarks: Optional[List[Dict[str, float]]] = None
    duration_seconds: Optional[int] = 5

class AssessmentMetrics(BaseModel):
    hand_shape_accuracy: float
    motion_accuracy: float
    gesture_timing: float
    position_accuracy: float
    overall_sign_accuracy: float

class FeedbackDetail(BaseModel):
    type: str # INCORRECT_HAND_SHAPE, INCORRECT_MOTION, INCORRECT_POSITION, TIMING_ISSUES, MISSING_COMPONENTS
    severity: str # "HIGH", "MEDIUM", "LOW"
    message: str
    correction_suggestion: str

class AssessmentResultOut(BaseModel):
    sign_id: int
    sign_name: str
    metrics: AssessmentMetrics
    feedback: List[FeedbackDetail]
    passed: bool
    timestamp: datetime = Field(default_factory=datetime.utcnow)

# Exact Performance Scoring Equation
class LearningPerformanceScore(BaseModel):
    gesture_accuracy_score: float # (40%)
    assessment_performance_score: float # (25%)
    lesson_completion_score: float # (15%)
    practice_consistency_score: float # (10%)
    skill_improvement_rate_score: float # (10%)
    final_learning_performance_score: float
    grade: str # A+, A, B, C, D

# Certification & Reports
class CertificationOut(BaseModel):
    id: int
    title: str
    level: CertificationLevel
    certificate_number: str
    final_score: float
    status: CertificationStatus
    issue_date: datetime
    verified_by: str
    verification_hash: str
    class Config:
        from_attributes = True

class NotificationOut(BaseModel):
    id: int
    title: str
    message: str
    type: NotificationType
    is_read: bool
    created_at: datetime
    class Config:
        from_attributes = True

class RecommendationOut(BaseModel):
    id: int
    title: str
    reason: str
    target_type: str
    target_id: Optional[int]
    priority: int
    is_completed: bool
    class Config:
        from_attributes = True

Token.model_rebuild()
