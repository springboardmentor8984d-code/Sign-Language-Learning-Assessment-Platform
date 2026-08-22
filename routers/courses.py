"""
Sign Language Course Management (spec Module 3).

Authorization note: adding a lesson to a course requires being that
course's creator OR an admin — not just "any instructor" — so one
instructor can't edit another's course. This is a deliberate resource-level
check on top of the role check.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import User, UserRole
from api_schemas import CourseCreate, CourseOut, LessonCreate, LessonOut, CourseProgressOut
from auth_utils import get_current_user, require_role
from services import course_service

router = APIRouter(prefix="/api/v1/courses", tags=["Course Management"])


@router.post("", response_model=CourseOut, status_code=status.HTTP_201_CREATED)
def create_course(
    payload: CourseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.instructor, UserRole.admin)),
):
    return course_service.create_course(
        db, payload.title, payload.description, payload.category, current_user.id
    )


@router.get("", response_model=list[CourseOut])
def browse_courses(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    """Any logged-in user can browse the published course catalog."""
    return course_service.list_courses(db, published_only=True)


@router.get("/{course_id}", response_model=CourseOut)
def get_course_detail(
    course_id: int, db: Session = Depends(get_db), _user: User = Depends(get_current_user)
):
    course = course_service.get_course(db, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    return course


@router.post("/{course_id}/lessons", response_model=LessonOut, status_code=status.HTTP_201_CREATED)
def add_lesson(
    course_id: int,
    payload: LessonCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.instructor, UserRole.admin)),
):
    course = course_service.get_course(db, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    if course.created_by != current_user.id and current_user.role != UserRole.admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the course's creator or an admin can add lessons to it.",
        )

    letters = payload.target_letters  # already validated + normalized by the schema
    return course_service.add_lesson(
        db, course_id, payload.title, payload.description, payload.order_index, letters
    )


@router.post("/{course_id}/enroll", status_code=status.HTTP_200_OK)
def enroll_in_course(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.learner)),
):
    course = course_service.get_course(db, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    enrollment = course_service.enroll_user(db, current_user.id, course_id)
    return {"status": "success", "message": f"Enrolled in '{course.title}'.", "enrollment_id": enrollment.id}


@router.get("/{course_id}/progress", response_model=CourseProgressOut)
def get_course_progress(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.learner)),
):
    course = course_service.get_course(db, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")

    enrollment = next(
        (e for e in course.enrollments if e.user_id == current_user.id), None
    )
    if not enrollment:
        raise HTTPException(status_code=403, detail="You're not enrolled in this course yet.")

    progress = course_service.compute_course_progress(db, current_user.id, course)
    return CourseProgressOut(
        course=course,
        enrolled_at=enrollment.enrolled_at.isoformat(),
        lessons=progress["lessons"],
        overall_percent_complete=progress["overall_percent_complete"],
    )
