from pydantic import BaseModel
from typing import Optional


class LearnerProfileCreate(BaseModel):
    college: str
    department: str
    year: int
    avatar: Optional[str] = None
    bio: Optional[str] = None


class LearnerProfileUpdate(BaseModel):
    college: Optional[str] = None
    department: Optional[str] = None
    year: Optional[int] = None
    avatar: Optional[str] = None
    bio: Optional[str] = None


class LearnerProfileResponse(BaseModel):
    profile_id: int
    user_id: int
    college: Optional[str]
    department: Optional[str]
    year: Optional[int]
    avatar: Optional[str]
    bio: Optional[str]

    class Config:
        from_attributes = True