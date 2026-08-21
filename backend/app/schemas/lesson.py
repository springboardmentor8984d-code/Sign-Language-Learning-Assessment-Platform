from pydantic import BaseModel, Field


class LessonSummary(BaseModel):
    id: int
    sign: str


class LessonDetail(BaseModel):
    id: int
    sign: str
    description: str = Field(..., description="How to physically form the sign")
    meaning: str = Field(..., description="What the sign means/represents")
    image: str = Field(..., description="Path to the reference image or video")
    difficulty: str = Field(..., description="Beginner | Intermediate | Advanced")
    expected_fingers: dict[str, str] = Field(
        default_factory=dict,
        description="Reference hand shape for this sign: finger name -> 'extended' | 'curled'. "
                    "Used by the Feedback Engine to compare against what the learner actually did. "
                    "Approximate/heuristic - real ASL hand shapes are more nuanced than a binary state."
    )
