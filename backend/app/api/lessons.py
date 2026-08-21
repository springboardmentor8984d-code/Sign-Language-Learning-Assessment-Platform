from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.content.course_service import CourseService
from app.content.lesson_service import LessonService
from app.database.session import get_db
from app.schemas.course import Lesson, LessonSummary, PracticeCapability
from app.services.auth_dependency import get_current_user
from app.services.learning_path_service import LearningPathService

router = APIRouter()


@router.get("/lessons", response_model=list[LessonSummary])
def get_lessons(
    difficulty: str | None = Query(None, description="Filter by difficulty, e.g. 'Beginner'"),
    recognition_mode: str | None = Query(None, description="Filter by 'static' or 'dynamic'"),
    db: Session = Depends(get_db),
) -> list[LessonSummary]:
    return CourseService(db).get_all_lessons(difficulty=difficulty, recognition_mode=recognition_mode)


@router.get("/lessons/{lesson_id}", response_model=Lesson)
def get_lesson(lesson_id: int, db: Session = Depends(get_db)) -> Lesson:
    lesson = LessonService(db).get_lesson_by_id(lesson_id)
    if lesson is None:
        raise HTTPException(status_code=404, detail=f"Lesson {lesson_id} not found")
    return lesson


@router.get("/lessons/{lesson_id}/practice-capability", response_model=PracticeCapability)
def get_practice_capability(lesson_id: int, db: Session = Depends(get_db)) -> PracticeCapability:
    """
    Phase 9: lets the frontend check, before ever touching the camera,
    whether AI practice can genuinely be offered for this lesson - so
    "Start Practice" can be hidden/disabled honestly instead of
    discovering the answer only after starting a session.
    """
    return CourseService(db).get_practice_capability(lesson_id)


@router.post("/lessons/{lesson_id}/view")
def mark_lesson_viewed(
    lesson_id: int, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)
) -> dict:
    """
    Phase 15: content completion for lessons that can't be AI-practiced
    (dynamic signs) still needs a real signal - this is that signal.
    The frontend calls this once the learner opens a lesson's detail view.
    Sprint 3: viewed-tracking is per-user (LearnerLessonProgress), so
    this now requires being logged in - it never did anything
    meaningful for an anonymous visitor anyway.
    """
    if LessonService(db).get_lesson_by_id(lesson_id) is None:
        raise HTTPException(status_code=404, detail=f"Lesson {lesson_id} not found")
    LearningPathService(db).mark_lesson_viewed(current_user["id"], lesson_id)
    return {"lesson_id": lesson_id, "viewed": True}


@router.get("/lessons/{lesson_id}/next-supported-lesson", response_model=Lesson | None)
def get_next_supported_lesson(lesson_id: int, db: Session = Depends(get_db)) -> Lesson | None:
    """
    Phase 13 (Auto Next): the next lesson in the course that the
    current model can genuinely AI-practice, skipping over any
    dynamic/unsupported lessons in between. Returns null if there
    isn't one (e.g. this is the last practicable letter).
    """
    return CourseService(db).get_next_supported_lesson(lesson_id)
