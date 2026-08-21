"""
course.py
-----------
Sprint 2 / Phase 2: domain schemas for the Course -> Module -> Lesson
learning architecture.

Design intent: these are Pydantic models used both as the API response
shape AND as the in-memory content representation (see
app/content/alphabet_content.py). Storage is still Python data
structures for this sprint (per your instructions - DB comes later),
but every field here is what a `courses`/`modules`/`lessons` table
would hold, so moving to PostgreSQL later is a storage-layer swap
under course_service.py, not a schema or route rewrite.

Kept intentionally simple - no over-engineering:
  - LearningObjective is just a short string, not its own entity with
    an id/relationships. A course/lesson lists a few of these.
  - PracticeConfiguration is embedded directly on Lesson rather than a
    separate joined table, since today it's a 1:1 relationship.
"""

from enum import Enum

from pydantic import BaseModel, Field


class RecognitionMode(str, Enum):
    """
    How (or whether) the current AI pipeline can genuinely assess this
    sign. See app/content/recognition_support.py for how this is
    determined from the ACTUAL trained model, not assumed.
    """
    static = "static"    # a single held hand-shape - the current classifier CAN evaluate this
    dynamic = "dynamic"  # requires motion over time (e.g. J, Z) - the current per-frame classifier structurally cannot


class Difficulty(str, Enum):
    beginner = "Beginner"
    intermediate = "Intermediate"
    advanced = "Advanced"


class CourseCategory(str, Enum):
    """The 6 categories named in the SRS. Only categories with real
    content get real courses this sprint - the rest exist as valid,
    empty catalog entries (see app/content/course_catalog.py)."""
    beginner_sign_language = "Beginner Sign Language"
    intermediate_sign_language = "Intermediate Sign Language"
    advanced_sign_language = "Advanced Sign Language"
    everyday_communication = "Everyday Communication"
    educational_vocabulary = "Educational Vocabulary"
    professional_communication = "Professional Communication"


class MediaReference(BaseModel):
    """
    Safe reference-media descriptor. Never a raw filesystem path - if
    no real asset exists yet, media_available is False and the
    frontend shows a placeholder instead of a broken image/video tag.
    """
    media_available: bool = False
    image_url: str | None = None
    video_url: str | None = None


class LearningObjective(BaseModel):
    id: str
    description: str


class Lesson(BaseModel):
    id: int
    module_id: str
    slug: str
    sign: str
    title: str
    description: str = Field(..., description="How to physically form the sign")
    meaning: str = Field(..., description="What the sign means/represents")
    instructions: list[str] = Field(default_factory=list, description="Step-by-step formation instructions")
    difficulty: Difficulty
    content_type: str = "fingerspelling_letter"
    media: MediaReference = Field(default_factory=MediaReference)
    recognition_mode: RecognitionMode
    recognition_available: bool                # can the CURRENT deployed model genuinely assess this, right now
    model_label: str | None = None              # exact class label this maps to in the model's classes_, if any
    practice_enabled: bool                      # is practice content-authored to be offered at all for this lesson
    order: int
    learning_objectives: list[LearningObjective] = Field(default_factory=list)
    expected_fingers: dict[str, str] = Field(
        default_factory=dict,
        description="Approximate reference hand shape (finger -> 'extended'|'curled'), used only as "
                    "supplementary feedback text - NOT what the AI model uses to predict. Real ASL hand "
                    "shapes are more nuanced than this binary state; documented as a heuristic.",
    )


class LessonSummary(BaseModel):
    """Lightweight card-view shape - enough for a course/module listing without N+1 detail fetches."""
    id: int
    sign: str
    title: str
    difficulty: Difficulty
    recognition_mode: RecognitionMode
    recognition_available: bool
    module_id: str
    order: int


class CourseModule(BaseModel):
    id: str
    course_id: str
    title: str
    description: str
    order: int
    lessons: list[LessonSummary] = Field(default_factory=list)


class Course(BaseModel):
    id: str
    slug: str
    title: str
    description: str
    category: CourseCategory
    difficulty: Difficulty
    estimated_duration: str  # human-readable, e.g. "2-3 hours" - not a hard scheduling commitment
    language: str = "en-US"
    is_active: bool = True
    modules: list[CourseModule] = Field(default_factory=list)
    learning_objectives: list[LearningObjective] = Field(default_factory=list)


class CourseSummary(BaseModel):
    """Catalog-list shape - one row per course/category, without the full module/lesson tree."""
    id: str
    slug: str
    title: str
    description: str
    category: CourseCategory
    difficulty: Difficulty | None = None
    is_active: bool
    lesson_count: int = 0


class PracticeCapability(BaseModel):
    """
    Phase 9: what the backend actually decides before letting a
    practice session start for a lesson. Returned as-is (not wrapped
    in the Sprint 1 error envelope - this is a normal, expected
    outcome, not an error) whenever practice cannot proceed.
    """
    practice_available: bool
    reason: str | None = None     # short machine-readable code, e.g. "DYNAMIC_RECOGNITION_NOT_AVAILABLE"
    message: str | None = None    # human-readable explanation for the UI
    lesson_id: int
