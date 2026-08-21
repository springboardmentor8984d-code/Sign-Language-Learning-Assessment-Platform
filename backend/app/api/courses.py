from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.content.course_service import CourseService
from app.database.session import get_db
from app.schemas.course import Course, CourseModule, CourseSummary, LessonSummary
from app.services.auth_dependency import get_current_user
from app.services.learning_path_service import LearningPathService

router = APIRouter()


@router.get("/courses", response_model=list[CourseSummary])
def get_courses(db: Session = Depends(get_db)) -> list[CourseSummary]:
    return CourseService(db).get_courses()


@router.get("/courses/{course_id}", response_model=Course)
def get_course(course_id: str, db: Session = Depends(get_db)) -> Course:
    course = CourseService(db).get_course(course_id)
    if course is None:
        raise HTTPException(status_code=404, detail=f"Course '{course_id}' not found")
    return course


@router.get("/courses/{course_id}/modules", response_model=list[CourseModule])
def get_course_modules(course_id: str, db: Session = Depends(get_db)) -> list[CourseModule]:
    modules = CourseService(db).get_modules(course_id)
    if modules is None:
        raise HTTPException(status_code=404, detail=f"Course '{course_id}' not found")
    return modules


@router.get("/courses/{course_id}/progress")
def get_course_progress(
    course_id: str, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)
) -> dict:
    """Phase 14/16: deterministic per-lesson status + mastery foundation for this course, for the logged-in learner."""
    if CourseService(db).get_course(course_id) is None:
        raise HTTPException(status_code=404, detail=f"Course '{course_id}' not found")
    return LearningPathService(db).get_course_progress(current_user["id"], course_id)


@router.get("/modules/{module_id}/lessons", response_model=list[LessonSummary])
def get_module_lessons(module_id: str, db: Session = Depends(get_db)) -> list[LessonSummary]:
    lessons = CourseService(db).get_lessons_for_module(module_id)
    if lessons is None:
        raise HTTPException(status_code=404, detail=f"Module '{module_id}' not found")
    return lessons
