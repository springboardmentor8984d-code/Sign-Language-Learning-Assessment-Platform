"""
Instructor-facing endpoints: dashboard overview, Course/Lesson content
management, and a read-only learners/analytics view.

Every route requires the `instructor` OR `admin` role (see
`get_current_instructor` in deps.py) -- backend-enforced, independent of
the frontend. Course/Lesson ownership (an Instructor may only edit their
own courses) is enforced inside `CourseContentService`.

Quiz/practice-assessment creation for Instructors is NOT duplicated here
-- it reuses the exact same builder endpoints as Admin
(`/api/v1/assessments/admin/*`, see assessments.py), which already accept
the Instructor role and scope results/listing to assessments the
instructor personally created.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.v1.deps import get_current_instructor
from app.database.session import get_db
from app.models.user import ROLE_ADMIN, User
from app.schemas.course_content import (
    CreateCourseRequest,
    CreateLessonRequest,
    UpdateCourseRequest,
    UpdateLessonRequest,
)
from app.services.analytics.admin_analytics_service import AdminAnalyticsService
from app.services.analytics.instructor_analytics_service import InstructorAnalyticsService
from app.services.course.course_content_service import (
    CourseContentService,
    CourseNotFoundError,
    CoursePermissionError,
)

router = APIRouter(prefix="/api/v1/instructor", tags=["Instructor"])
course_service = CourseContentService()
analytics_service = InstructorAnalyticsService()
admin_analytics_service = AdminAnalyticsService()  # reused read-only for the learner list


def _serialize_course(course) -> dict:
    return {
        "id": course.id,
        "title": course.title,
        "description": course.description,
        "status": course.status,
        "created_at": course.created_at.isoformat(),
        "lessons": [_serialize_lesson(l) for l in course.lessons],
    }


def _serialize_lesson(lesson) -> dict:
    return {
        "id": lesson.id,
        "course_id": lesson.course_id,
        "order": lesson.order,
        "title": lesson.title,
        "content": lesson.content,
        "gesture_focus": lesson.gesture_focus,
    }


# ======================================================================
# Dashboard
# ======================================================================
@router.get("/overview")
async def get_overview(
    current_user: User = Depends(get_current_instructor), db: Session = Depends(get_db)
) -> dict:
    overview = analytics_service.get_overview(db, current_user.id)
    overview["recent_learner_activity"] = analytics_service.get_recent_learner_activity(db)
    overview["course_performance"] = analytics_service.get_course_performance(db, current_user.id)
    overview["learner_progress_summary"] = analytics_service.get_learner_progress_summary(db)
    return overview


# ======================================================================
# Courses
# ======================================================================
@router.get("/courses")
async def list_my_courses(
    current_user: User = Depends(get_current_instructor), db: Session = Depends(get_db)
) -> list[dict]:
    scope = None if current_user.role == ROLE_ADMIN else current_user.id
    courses = course_service.list_courses(db, created_by=scope)
    return [_serialize_course(c) for c in courses]


@router.post("/courses")
async def create_course(
    payload: CreateCourseRequest,
    current_user: User = Depends(get_current_instructor),
    db: Session = Depends(get_db),
) -> dict:
    course = course_service.create_course(db, current_user.id, payload.title, payload.description or "")
    return _serialize_course(course)


@router.get("/courses/{course_id}")
async def get_course(
    course_id: str, current_user: User = Depends(get_current_instructor), db: Session = Depends(get_db)
) -> dict:
    try:
        course = course_service.get_course(db, course_id)
    except CourseNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return _serialize_course(course)


@router.patch("/courses/{course_id}")
async def update_course(
    course_id: str,
    payload: UpdateCourseRequest,
    current_user: User = Depends(get_current_instructor),
    db: Session = Depends(get_db),
) -> dict:
    try:
        course = course_service.update_course(db, course_id, current_user, **payload.model_dump(exclude_unset=True))
    except CourseNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except CoursePermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return _serialize_course(course)


@router.delete("/courses/{course_id}")
async def delete_course(
    course_id: str, current_user: User = Depends(get_current_instructor), db: Session = Depends(get_db)
) -> dict:
    try:
        course_service.delete_course(db, course_id, current_user)
    except CourseNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except CoursePermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return {"deleted": True, "course_id": course_id}


# ======================================================================
# Lessons
# ======================================================================
@router.post("/courses/{course_id}/lessons")
async def add_lesson(
    course_id: str,
    payload: CreateLessonRequest,
    current_user: User = Depends(get_current_instructor),
    db: Session = Depends(get_db),
) -> dict:
    try:
        lesson = course_service.add_lesson(
            db, course_id, current_user, payload.title, payload.content or "", payload.gesture_focus
        )
    except CourseNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except CoursePermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return _serialize_lesson(lesson)


@router.patch("/lessons/{lesson_id}")
async def update_lesson(
    lesson_id: str,
    payload: UpdateLessonRequest,
    current_user: User = Depends(get_current_instructor),
    db: Session = Depends(get_db),
) -> dict:
    try:
        lesson = course_service.update_lesson(db, lesson_id, current_user, **payload.model_dump(exclude_unset=True))
    except CourseNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except CoursePermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return _serialize_lesson(lesson)


@router.delete("/lessons/{lesson_id}")
async def delete_lesson(
    lesson_id: str, current_user: User = Depends(get_current_instructor), db: Session = Depends(get_db)
) -> dict:
    try:
        course_service.delete_lesson(db, lesson_id, current_user)
    except CourseNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except CoursePermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    return {"deleted": True, "lesson_id": lesson_id}


# ======================================================================
# Learners (read-only; Instructors do NOT get user-management powers)
# ======================================================================
@router.get("/learners")
async def list_learners(
    current_user: User = Depends(get_current_instructor), db: Session = Depends(get_db)
) -> list[dict]:
    return admin_analytics_service.get_user_performance(db)
