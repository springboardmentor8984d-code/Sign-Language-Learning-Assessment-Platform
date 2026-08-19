from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List

from backend.app.database.session import get_db
from backend.app.core.dependencies import get_current_user
from backend.app.core.roles import require_any_role
from backend.app.models.user import User
from backend.app.models.course import Course
from backend.app.models.course_module import CourseModule
from backend.app.models.course_lesson import CourseLesson
from backend.app.models.course_enrollment import CourseEnrollment
from backend.app.models.lesson_completion import LessonCompletion
from backend.app.models.course_assessment import CourseAssessment
from backend.app.models.assessment_attempt import AssessmentAttempt
from backend.app.models.certificate import Certificate

router = APIRouter(
    prefix="/courses",
    tags=["Courses"]
)


class CourseCreateSchema(BaseModel):
    title: str
    description: Optional[str] = None
    difficulty: str = "BEGINNER"
    duration_hours: float = 0.0
    passing_score: float = 70.0
    thumbnail_url: Optional[str] = None
    is_published: bool = True


class CourseUpdateSchema(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    difficulty: Optional[str] = None
    duration_hours: Optional[float] = None
    passing_score: Optional[float] = None
    thumbnail_url: Optional[str] = None
    is_published: Optional[bool] = None


@router.get("")
def get_courses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List available courses."""
    if current_user.role in ["ADMIN", "INSTRUCTOR"]:
        courses = db.query(Course).all()
    else:
        courses = db.query(Course).filter(Course.is_published == True).all()

    # Get enrollments for current user
    user_enrollments = {
        e.course_id: e for e in db.query(CourseEnrollment).filter(
            CourseEnrollment.user_id == current_user.user_id
        ).all()
    }

    result = []
    for c in courses:
        modules = db.query(CourseModule).filter(CourseModule.course_id == c.course_id).all()
        module_ids = [m.module_id for m in modules]
        total_lessons = db.query(CourseLesson).filter(CourseLesson.module_id.in_(module_ids)).count() if module_ids else 0
        assessment = db.query(CourseAssessment).filter(CourseAssessment.course_id == c.course_id).first()

        enrollment = user_enrollments.get(c.course_id)

        # Calculate user progress if enrolled
        progress_pct = 0.0
        if enrollment and total_lessons > 0:
            all_lessons = db.query(CourseLesson.lesson_id).filter(CourseLesson.module_id.in_(module_ids)).all()
            all_lesson_ids = [l[0] for l in all_lessons]
            completed_count = db.query(LessonCompletion).filter(
                LessonCompletion.user_id == current_user.user_id,
                LessonCompletion.course_lesson_id.in_(all_lesson_ids)
            ).count()
            progress_pct = round((completed_count / total_lessons) * 100, 1)

        result.append({
            "course_id": c.course_id,
            "title": c.title,
            "description": c.description,
            "difficulty": c.difficulty,
            "duration_hours": c.duration_hours,
            "passing_score": c.passing_score,
            "thumbnail_url": c.thumbnail_url,
            "is_published": c.is_published,
            "total_modules": len(modules),
            "total_lessons": total_lessons,
            "has_assessment": assessment is not None,
            "is_enrolled": enrollment is not None,
            "enrollment_status": enrollment.status if enrollment else None,
            "progress_percentage": progress_pct,
            "created_at": c.created_at.isoformat() if c.created_at else None
        })

    return result


@router.get("/my-courses")
def get_my_courses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """List enrolled courses for current learner with progress calculation."""
    enrollments = db.query(CourseEnrollment).filter(
        CourseEnrollment.user_id == current_user.user_id
    ).all()

    result = []
    for en in enrollments:
        c = db.query(Course).filter(Course.course_id == en.course_id).first()
        if not c:
            continue

        modules = db.query(CourseModule).filter(CourseModule.course_id == c.course_id).all()
        module_ids = [m.module_id for m in modules]

        total_lessons = 0
        completed_lessons = 0
        if module_ids:
            all_lessons = db.query(CourseLesson.lesson_id).filter(CourseLesson.module_id.in_(module_ids)).all()
            all_lesson_ids = [l[0] for l in all_lessons]
            total_lessons = len(all_lesson_ids)

            if all_lesson_ids:
                completed_lessons = db.query(LessonCompletion).filter(
                    LessonCompletion.user_id == current_user.user_id,
                    LessonCompletion.course_lesson_id.in_(all_lesson_ids)
                ).count()

        progress_pct = round((completed_lessons / total_lessons * 100), 1) if total_lessons > 0 else 0.0

        assessment = db.query(CourseAssessment).filter(CourseAssessment.course_id == c.course_id).first()

        result.append({
            "enrollment_id": en.enrollment_id,
            "course_id": c.course_id,
            "title": c.title,
            "description": c.description,
            "difficulty": c.difficulty,
            "duration_hours": c.duration_hours,
            "thumbnail_url": c.thumbnail_url,
            "enrolled_at": en.enrolled_at.isoformat() if en.enrolled_at else None,
            "status": en.status,
            "completed_at": en.completed_at.isoformat() if en.completed_at else None,
            "total_lessons": total_lessons,
            "completed_lessons": completed_lessons,
            "progress_percentage": progress_pct,
            "assessment_id": assessment.assessment_id if assessment else None
        })

    return result


@router.get("/{course_id}")
def get_course_detail(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Detailed view of a single course with modules, lessons, and completion status."""
    course = db.query(Course).filter(Course.course_id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    enrollment = db.query(CourseEnrollment).filter(
        CourseEnrollment.user_id == current_user.user_id,
        CourseEnrollment.course_id == course_id
    ).first()

    # Get completed lesson IDs for this user
    user_completed_lesson_ids = set()
    completions = db.query(LessonCompletion.course_lesson_id).filter(
        LessonCompletion.user_id == current_user.user_id
    ).all()
    user_completed_lesson_ids = {c[0] for c in completions}

    modules = db.query(CourseModule).filter(
        CourseModule.course_id == course_id
    ).order_by(CourseModule.order_index).all()

    module_data = []
    total_lessons = 0
    completed_lessons = 0

    for m in modules:
        lessons = db.query(CourseLesson).filter(
            CourseLesson.module_id == m.module_id
        ).order_by(CourseLesson.order_index).all()

        lesson_list = []
        for l in lessons:
            total_lessons += 1
            is_comp = l.lesson_id in user_completed_lesson_ids
            if is_comp:
                completed_lessons += 1

            lesson_list.append({
                "lesson_id": l.lesson_id,
                "title": l.title,
                "content": l.content,
                "sign_letter": l.sign_letter,
                "image_url": l.image_url,
                "order_index": l.order_index,
                "is_completed": is_comp
            })

        module_data.append({
            "module_id": m.module_id,
            "title": m.title,
            "description": m.description,
            "order_index": m.order_index,
            "lessons": lesson_list
        })

    assessment = db.query(CourseAssessment).filter(CourseAssessment.course_id == course_id).first()

    cert = db.query(Certificate).filter(
        Certificate.user_id == current_user.user_id,
        Certificate.course_id == course_id
    ).first()

    progress_pct = round((completed_lessons / total_lessons * 100), 1) if total_lessons > 0 else 0.0

    # Assessment pass check
    has_passed_assessment = False
    best_attempt_score = 0.0
    if assessment:
        attempts = db.query(AssessmentAttempt).filter(
            AssessmentAttempt.assessment_id == assessment.assessment_id,
            AssessmentAttempt.user_id == current_user.user_id,
            AssessmentAttempt.status == "COMPLETED"
        ).all()
        has_passed_assessment = any(att.passed for att in attempts)
        best_attempt_score = max([att.score_percentage for att in attempts], default=0.0)

    lessons_all_completed = (total_lessons > 0 and completed_lessons >= total_lessons) or (total_lessons == 0 and completed_lessons > 0)
    is_eligible = (cert is not None) or (lessons_all_completed and has_passed_assessment)

    return {
        "course_id": course.course_id,
        "title": course.title,
        "description": course.description,
        "difficulty": course.difficulty,
        "duration_hours": course.duration_hours,
        "passing_score": course.passing_score,
        "thumbnail_url": course.thumbnail_url,
        "is_published": course.is_published,
        "is_enrolled": enrollment is not None,
        "enrollment_status": enrollment.status if enrollment else None,
        "total_lessons": total_lessons,
        "completed_lessons": completed_lessons,
        "progress_percentage": progress_pct,
        "is_eligible_for_certificate": is_eligible,
        "has_passed_assessment": has_passed_assessment,
        "best_attempt_score": best_attempt_score,
        "modules": module_data,
        "assessment": {
            "assessment_id": assessment.assessment_id,
            "title": assessment.title,
            "total_questions": assessment.total_questions,
            "passing_score": assessment.passing_score,
            "max_attempts": assessment.max_attempts,
            "time_limit_minutes": assessment.time_limit_minutes
        } if assessment else None,
        "certificate": {
            "certificate_id": cert.certificate_id,
            "cert_code": cert.cert_code,
            "cert_level": cert.cert_level,
            "score_percentage": cert.score_percentage,
            "issued_at": cert.issued_at.isoformat() if cert.issued_at else None
        } if cert else None
    }



@router.post("/{course_id}/enroll")
def enroll_in_course(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Enroll current learner into a course."""
    course = db.query(Course).filter(Course.course_id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    existing = db.query(CourseEnrollment).filter(
        CourseEnrollment.user_id == current_user.user_id,
        CourseEnrollment.course_id == course_id
    ).first()

    if existing:
        return {
            "message": "Already enrolled",
            "enrollment_id": existing.enrollment_id,
            "status": existing.status
        }

    enrollment = CourseEnrollment(
        user_id=current_user.user_id,
        course_id=course_id,
        enrolled_at=datetime.utcnow(),
        status="ENROLLED"
    )
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)

    return {
        "message": "Successfully enrolled in course",
        "enrollment_id": enrollment.enrollment_id,
        "status": enrollment.status
    }


@router.post("/lessons/{lesson_id}/complete")
def complete_lesson(
    lesson_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Mark a course lesson as completed."""
    lesson = db.query(CourseLesson).filter(CourseLesson.lesson_id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")

    existing = db.query(LessonCompletion).filter(
        LessonCompletion.user_id == current_user.user_id,
        LessonCompletion.course_lesson_id == lesson_id
    ).first()

    if not existing:
        completion = LessonCompletion(
            user_id=current_user.user_id,
            course_lesson_id=lesson_id,
            completed_at=datetime.utcnow()
        )
        db.add(completion)
        db.commit()

    return {"message": "Lesson marked as completed", "lesson_id": lesson_id}


@router.post("", dependencies=[Depends(require_any_role(["ADMIN", "INSTRUCTOR"]))])
def create_course(
    data: CourseCreateSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Create a new course (Instructor or Admin)."""
    course = Course(
        title=data.title,
        description=data.description,
        instructor_id=current_user.user_id,
        difficulty=data.difficulty,
        duration_hours=data.duration_hours,
        passing_score=data.passing_score,
        thumbnail_url=data.thumbnail_url,
        is_published=data.is_published,
        cert_level_thresholds={
            "BEGINNER": 70,
            "INTERMEDIATE": 80,
            "ADVANCED": 90,
            "PROFESSIONAL": 95
        }
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    return {"message": "Course created successfully", "course_id": course.course_id}


@router.put("/{course_id}", dependencies=[Depends(require_any_role(["ADMIN", "INSTRUCTOR"]))])
def update_course(
    course_id: int,
    data: CourseUpdateSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update a course (Instructor or Admin)."""
    course = db.query(Course).filter(Course.course_id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    if data.title is not None:
        course.title = data.title
    if data.description is not None:
        course.description = data.description
    if data.difficulty is not None:
        course.difficulty = data.difficulty
    if data.duration_hours is not None:
        course.duration_hours = data.duration_hours
    if data.passing_score is not None:
        course.passing_score = data.passing_score
    if data.thumbnail_url is not None:
        course.thumbnail_url = data.thumbnail_url
    if data.is_published is not None:
        course.is_published = data.is_published

    db.commit()
    return {"message": "Course updated successfully"}


@router.delete("/{course_id}", dependencies=[Depends(require_any_role(["ADMIN", "INSTRUCTOR"]))])
def delete_course(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a course (Admin or Instructor). If learners are enrolled, unpublishes instead of hard-deleting to preserve learner records."""
    course = db.query(Course).filter(Course.course_id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    # Non-admin instructors can only delete their own courses
    if current_user.role == "INSTRUCTOR" and course.instructor_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="You can only delete your own courses")

    # Check for active enrollments
    enrollment_count = db.query(CourseEnrollment).filter(
        CourseEnrollment.course_id == course_id
    ).count()

    if enrollment_count > 0:
        # Safe: unpublish instead of destroy to preserve learner history
        course.is_published = False
        db.commit()
        return {
            "message": f"Course has {enrollment_count} enrolled learner(s). It has been unpublished to preserve learner records. To fully remove, first reassign or remove all enrollments.",
            "action": "unpublished",
            "course_id": course_id
        }
    else:
        # No enrollments — safe to hard delete
        db.delete(course)
        db.commit()
        return {
            "message": "Course deleted successfully",
            "action": "deleted",
            "course_id": course_id
        }
