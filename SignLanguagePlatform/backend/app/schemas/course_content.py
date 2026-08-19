from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class CreateCourseRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    description: Optional[str] = Field(default="", max_length=2000)


class UpdateCourseRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    status: Optional[str] = Field(default=None, pattern="^(draft|published)$")


class CreateLessonRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    content: Optional[str] = Field(default="", max_length=5000)
    gesture_focus: Optional[str] = Field(default=None, max_length=20)


class UpdateLessonRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    content: Optional[str] = Field(default=None, max_length=5000)
    gesture_focus: Optional[str] = Field(default=None, max_length=20)


class AddTrainerNoteRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
