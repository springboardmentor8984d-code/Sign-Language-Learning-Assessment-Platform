from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.predict import Landmark


# --------------------------------------------------------------------- #
# Admin: Assessment Builder (Part 7-10)
# --------------------------------------------------------------------- #
class CreatePracticeAssessmentRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: Optional[str] = Field(default="", max_length=1000)
    gestures: List[str] = Field(..., min_length=1, description="Letters the learner must perform, e.g. ['A','B','D']")
    passing_score: float = Field(default=75.0, ge=0, le=100)
    time_limit_seconds: Optional[int] = Field(default=None, ge=1)
    randomize_questions: bool = True


class PictureQuestionInput(BaseModel):
    image_label: str = Field(..., description="The letter shown in the reference image")
    options: List[str] = Field(..., min_length=2, max_length=6, description="Multiple-choice options")


class CreatePictureAssessmentRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: Optional[str] = Field(default="", max_length=1000)
    questions: List[PictureQuestionInput] = Field(..., min_length=1)
    passing_score: float = Field(default=70.0, ge=0, le=100)
    time_limit_seconds: Optional[int] = Field(default=None, ge=1)
    randomize_questions: bool = True
    randomize_options: bool = True


class UpdateAssessmentRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    passing_score: Optional[float] = Field(default=None, ge=0, le=100)
    time_limit_seconds: Optional[int] = Field(default=None, ge=1)
    randomize_questions: Optional[bool] = None
    randomize_options: Optional[bool] = None


class AssessmentOut(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    type: str
    passing_score: float
    question_count: int
    time_limit_seconds: Optional[int] = None
    randomize_questions: bool
    randomize_options: bool
    status: str
    is_self_assessment: bool
    created_at: str

    class Config:
        from_attributes = True

    @classmethod
    def from_model(cls, assessment) -> "AssessmentOut":
        return cls(
            id=assessment.id,
            title=assessment.title,
            description=assessment.description,
            type=assessment.type,
            passing_score=assessment.passing_score,
            question_count=assessment.question_count,
            time_limit_seconds=assessment.time_limit_seconds,
            randomize_questions=assessment.randomize_questions,
            randomize_options=assessment.randomize_options,
            status=assessment.status,
            is_self_assessment=assessment.is_self_assessment,
            created_at=assessment.created_at.isoformat(),
        )


# --------------------------------------------------------------------- #
# Learner: taking an assessment (Part 4)
# --------------------------------------------------------------------- #
class SelfAssessmentRequest(BaseModel):
    question_count: int = Field(default=10, ge=1, le=26)
    passing_score: float = Field(default=75.0, ge=0, le=100)
    assessment_type: str = Field(default="practice", pattern="^(practice|picture)$")


class StartAttemptResponse(BaseModel):
    attempt_id: str
    assessment_id: str
    assessment_title: str
    assessment_type: str
    total_questions: int
    passing_score: float


class SubmitPictureAnswerRequest(BaseModel):
    question_id: str
    selected_option: str


class SubmitPracticeAnswerRequest(BaseModel):
    question_id: str
    predicted_label: str
    stable_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    response_time_seconds: Optional[float] = Field(default=None, ge=0)
    landmark_sequence: Optional[List[List[Landmark]]] = None
    feedback: Optional[List[dict]] = None
