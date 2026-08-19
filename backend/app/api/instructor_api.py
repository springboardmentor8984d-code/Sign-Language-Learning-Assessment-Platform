import os
import uuid
import base64
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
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
from backend.app.models.assessment_attempt import AssessmentAttempt
from backend.app.models.assessment_answer import AssessmentAnswer
from backend.app.models.certificate import Certificate
from backend.app.models.course_assessment import CourseAssessment
from backend.app.models.assessment_question import AssessmentQuestion
from backend.app.models.lesson_completion import LessonCompletion

router = APIRouter(
    prefix="/instructor",
    tags=["Instructor"]
)


class ModuleCreateSchema(BaseModel):
    title: str
    description: Optional[str] = None
    order_index: int = 1


class ModuleUpdateSchema(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    order_index: Optional[int] = None


class LessonCreateSchema(BaseModel):
    title: str
    content: Optional[str] = None
    sign_letter: Optional[str] = None
    image_url: Optional[str] = None
    order_index: int = 1


class LessonUpdateSchema(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    sign_letter: Optional[str] = None
    image_url: Optional[str] = None
    order_index: Optional[int] = None


class AssessmentCreateSchema(BaseModel):
    title: str
    total_questions: int = 10
    passing_score: float = 70.0
    max_attempts: int = 3
    time_limit_minutes: int = 0


class AssessmentUpdateSchema(BaseModel):
    title: Optional[str] = None
    total_questions: Optional[int] = None
    passing_score: Optional[float] = None
    max_attempts: Optional[int] = None
    time_limit_minutes: Optional[int] = None


class QuestionCreateSchema(BaseModel):
    sign_letter: str
    order_index: int = 1


@router.get("/dashboard", dependencies=[Depends(require_any_role(["INSTRUCTOR", "ADMIN"]))])
def instructor_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Instructor overview metrics."""
    if current_user.role == "ADMIN":
        courses = db.query(Course).all()
    else:
        courses = db.query(Course).filter(Course.instructor_id == current_user.user_id).all()

    course_ids = [c.course_id for c in courses]

    total_enrollments = db.query(CourseEnrollment).filter(
        CourseEnrollment.course_id.in_(course_ids)
    ).count() if course_ids else 0

    total_completions = db.query(CourseEnrollment).filter(
        CourseEnrollment.course_id.in_(course_ids),
        CourseEnrollment.status == "COMPLETED"
    ).count() if course_ids else 0

    assessment_attempts = db.query(AssessmentAttempt).filter(
        AssessmentAttempt.course_id.in_(course_ids)
    ).count() if course_ids else 0

    certificates_issued = db.query(Certificate).filter(
        Certificate.course_id.in_(course_ids)
    ).count() if course_ids else 0

    return {
        "instructor_name": current_user.full_name,
        "total_courses": len(courses),
        "total_enrolled_learners": total_enrollments,
        "completed_learners": total_completions,
        "assessment_attempts": assessment_attempts,
        "certificates_issued": certificates_issued,
        "courses": [
            {
                "course_id": c.course_id,
                "title": c.title,
                "difficulty": c.difficulty,
                "is_published": c.is_published,
                "passing_score": c.passing_score
            } for c in courses
        ]
    }


@router.get("/learners", dependencies=[Depends(require_any_role(["INSTRUCTOR", "ADMIN"]))])
def get_instructor_learners(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """View learners enrolled in instructor's courses."""
    if current_user.role == "ADMIN":
        courses = db.query(Course).all()
    else:
        courses = db.query(Course).filter(Course.instructor_id == current_user.user_id).all()

    course_ids = [c.course_id for c in courses]
    if not course_ids:
        return []

    enrollments = db.query(CourseEnrollment).filter(
        CourseEnrollment.course_id.in_(course_ids)
    ).all()

    result = []
    for en in enrollments:
        learner = db.query(User).filter(User.user_id == en.user_id).first()
        course = db.query(Course).filter(Course.course_id == en.course_id).first()
        if not learner or not course:
            continue

        attempts = db.query(AssessmentAttempt).filter(
            AssessmentAttempt.user_id == learner.user_id,
            AssessmentAttempt.course_id == course.course_id
        ).order_by(AssessmentAttempt.started_at.desc()).all()

        best_score = max([att.score_percentage for att in attempts], default=None)

        result.append({
            "enrollment_id": en.enrollment_id,
            "learner_id": learner.user_id,
            "learner_name": learner.full_name,
            "learner_email": learner.email,
            "course_id": course.course_id,
            "course_title": course.title,
            "enrolled_at": en.enrolled_at.isoformat() if en.enrolled_at else None,
            "status": en.status,
            "assessment_attempts": len(attempts),
            "best_assessment_score": best_score
        })

    return result


@router.get("/learners/{learner_id}/detail", dependencies=[Depends(require_any_role(["INSTRUCTOR", "ADMIN"]))])
def get_instructor_learner_detail(
    learner_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Detailed learner progress for a learner in instructor's courses."""
    learner = db.query(User).filter(User.user_id == learner_id).first()
    if not learner:
        raise HTTPException(status_code=404, detail="Learner not found")

    if current_user.role == "ADMIN":
        courses = db.query(Course).all()
    else:
        courses = db.query(Course).filter(Course.instructor_id == current_user.user_id).all()

    course_ids = [c.course_id for c in courses]

    enrollments = db.query(CourseEnrollment).filter(
        CourseEnrollment.user_id == learner_id,
        CourseEnrollment.course_id.in_(course_ids)
    ).all() if course_ids else []

    course_progress = []
    for en in enrollments:
        c = db.query(Course).filter(Course.course_id == en.course_id).first()
        attempts = db.query(AssessmentAttempt).filter(
            AssessmentAttempt.user_id == learner_id,
            AssessmentAttempt.course_id == en.course_id
        ).order_by(AssessmentAttempt.started_at.desc()).all()

        cert = db.query(Certificate).filter(
            Certificate.user_id == learner_id,
            Certificate.course_id == en.course_id
        ).first()

        course_progress.append({
            "course_id": en.course_id,
            "course_title": c.title if c else "Unknown",
            "status": en.status,
            "enrolled_at": en.enrolled_at.isoformat() if en.enrolled_at else None,
            "assessment_attempts": len(attempts),
            "best_score": max([a.score_percentage for a in attempts], default=None),
            "has_certificate": cert is not None,
            "cert_code": cert.cert_code if cert else None
        })

    return {
        "learner": {
            "user_id": learner.user_id,
            "full_name": learner.full_name,
            "email": learner.email
        },
        "course_progress": course_progress
    }


# ─── MODULE CRUD ──────────────────────────────────────────────────────────────

@router.post("/courses/{course_id}/modules", dependencies=[Depends(require_any_role(["INSTRUCTOR", "ADMIN"]))])
def add_module(
    course_id: int,
    data: ModuleCreateSchema,
    db: Session = Depends(get_db)
):
    """Add a module to a course."""
    course = db.query(Course).filter(Course.course_id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    module = CourseModule(
        course_id=course_id,
        title=data.title,
        description=data.description,
        order_index=data.order_index
    )
    db.add(module)
    db.commit()
    db.refresh(module)
    return {"message": "Module created successfully", "module_id": module.module_id}


@router.put("/modules/{module_id}", dependencies=[Depends(require_any_role(["INSTRUCTOR", "ADMIN"]))])
def update_module(
    module_id: int,
    data: ModuleUpdateSchema,
    db: Session = Depends(get_db)
):
    """Update a course module."""
    module = db.query(CourseModule).filter(CourseModule.module_id == module_id).first()
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")

    if data.title is not None:
        module.title = data.title
    if data.description is not None:
        module.description = data.description
    if data.order_index is not None:
        module.order_index = data.order_index

    db.commit()
    return {"message": "Module updated successfully"}


@router.delete("/modules/{module_id}", dependencies=[Depends(require_any_role(["INSTRUCTOR", "ADMIN"]))])
def delete_module(
    module_id: int,
    db: Session = Depends(get_db)
):
    """Delete a module and all its lessons."""
    module = db.query(CourseModule).filter(CourseModule.module_id == module_id).first()
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")

    # Get lesson IDs to delete completions
    lesson_ids = [l.lesson_id for l in db.query(CourseLesson.lesson_id).filter(
        CourseLesson.module_id == module_id
    ).all()]

    if lesson_ids:
        db.query(LessonCompletion).filter(
            LessonCompletion.course_lesson_id.in_(lesson_ids)
        ).delete(synchronize_session=False)

    db.query(CourseLesson).filter(CourseLesson.module_id == module_id).delete(synchronize_session=False)
    db.delete(module)
    db.commit()
    return {"message": "Module and all its lessons deleted successfully"}


# ─── LESSON CRUD ──────────────────────────────────────────────────────────────

@router.post("/modules/{module_id}/lessons", dependencies=[Depends(require_any_role(["INSTRUCTOR", "ADMIN"]))])
def add_lesson(
    module_id: int,
    data: LessonCreateSchema,
    db: Session = Depends(get_db)
):
    """Add a lesson to a course module."""
    module = db.query(CourseModule).filter(CourseModule.module_id == module_id).first()
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")

    lesson = CourseLesson(
        module_id=module_id,
        title=data.title,
        content=data.content,
        sign_letter=data.sign_letter,
        image_url=data.image_url,
        order_index=data.order_index
    )
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return {"message": "Lesson created successfully", "lesson_id": lesson.lesson_id}


@router.put("/lessons/{lesson_id}", dependencies=[Depends(require_any_role(["INSTRUCTOR", "ADMIN"]))])
def update_lesson(
    lesson_id: int,
    data: LessonUpdateSchema,
    db: Session = Depends(get_db)
):
    """Update a lesson's content."""
    lesson = db.query(CourseLesson).filter(CourseLesson.lesson_id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")

    if data.title is not None:
        lesson.title = data.title
    if data.content is not None:
        lesson.content = data.content
    if data.sign_letter is not None:
        lesson.sign_letter = data.sign_letter.upper() if data.sign_letter else None
    if data.image_url is not None:
        lesson.image_url = data.image_url
    if data.order_index is not None:
        lesson.order_index = data.order_index

    db.commit()
    return {"message": "Lesson updated successfully"}


@router.delete("/lessons/{lesson_id}", dependencies=[Depends(require_any_role(["INSTRUCTOR", "ADMIN"]))])
def delete_lesson(
    lesson_id: int,
    db: Session = Depends(get_db)
):
    """Delete a lesson."""
    lesson = db.query(CourseLesson).filter(CourseLesson.lesson_id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")

    # Remove completion records first
    db.query(LessonCompletion).filter(
        LessonCompletion.course_lesson_id == lesson_id
    ).delete(synchronize_session=False)

    db.delete(lesson)
    db.commit()
    return {"message": "Lesson deleted successfully"}


@router.post("/lessons/{lesson_id}/upload-image", dependencies=[Depends(require_any_role(["INSTRUCTOR", "ADMIN"]))])
async def upload_lesson_image(
    lesson_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload an image for a lesson. Stores the image as a data URL in image_url."""
    lesson = db.query(CourseLesson).filter(CourseLesson.lesson_id == lesson_id).first()
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")

    # Validate file type
    allowed_types = ["image/jpeg", "image/png", "image/webp", "image/gif"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type. Allowed: {', '.join(allowed_types)}"
        )

    # Read file and convert to base64 data URL
    contents = await file.read()
    if len(contents) > 5 * 1024 * 1024:  # 5MB limit
        raise HTTPException(status_code=400, detail="Image file must be smaller than 5MB")

    b64 = base64.b64encode(contents).decode("utf-8")
    data_url = f"data:{file.content_type};base64,{b64}"

    lesson.image_url = data_url
    db.commit()

    return {"message": "Image uploaded successfully", "lesson_id": lesson_id}


# ─── ASSESSMENT CRUD ──────────────────────────────────────────────────────────

@router.post("/courses/{course_id}/assessments", dependencies=[Depends(require_any_role(["INSTRUCTOR", "ADMIN"]))])
def create_assessment(
    course_id: int,
    data: AssessmentCreateSchema,
    db: Session = Depends(get_db)
):
    """Create an assessment for a course."""
    course = db.query(Course).filter(Course.course_id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    assessment = CourseAssessment(
        course_id=course_id,
        title=data.title,
        total_questions=data.total_questions,
        passing_score=data.passing_score,
        max_attempts=data.max_attempts,
        time_limit_minutes=data.time_limit_minutes
    )
    db.add(assessment)
    db.commit()
    db.refresh(assessment)
    return {
        "message": "Assessment created successfully",
        "assessment_id": assessment.assessment_id
    }


@router.get("/courses/{course_id}/assessments", dependencies=[Depends(require_any_role(["INSTRUCTOR", "ADMIN"]))])
def get_course_assessments(
    course_id: int,
    db: Session = Depends(get_db)
):
    """List all ACTIVE assessments for a course (excludes soft-deleted)."""
    assessments = db.query(CourseAssessment).filter(
        CourseAssessment.course_id == course_id,
        CourseAssessment.is_active == True
    ).all()

    result = []
    for a in assessments:
        questions = db.query(AssessmentQuestion).filter(
            AssessmentQuestion.assessment_id == a.assessment_id
        ).order_by(AssessmentQuestion.order_index).all()

        result.append({
            "assessment_id": a.assessment_id,
            "title": a.title,
            "total_questions": a.total_questions,
            "passing_score": a.passing_score,
            "max_attempts": a.max_attempts,
            "time_limit_minutes": a.time_limit_minutes,
            "questions": [
                {
                    "question_id": q.question_id,
                    "sign_letter": q.sign_letter,
                    "order_index": q.order_index
                } for q in questions
            ]
        })

    return result


@router.put("/assessments/{assessment_id}", dependencies=[Depends(require_any_role(["INSTRUCTOR", "ADMIN"]))])
def update_assessment(
    assessment_id: int,
    data: AssessmentUpdateSchema,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Update an assessment configuration (Title, passing score, questions count, max attempts increase/decrease)."""
    assessment = db.query(CourseAssessment).filter(
        CourseAssessment.assessment_id == assessment_id
    ).first()
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")

    # Instructor course permission check
    if current_user.role == "INSTRUCTOR":
        course = db.query(Course).filter(Course.course_id == assessment.course_id).first()
        if course and course.instructor_id != current_user.user_id:
            raise HTTPException(status_code=403, detail="You can only manage assessments for courses you instruct")

    if data.title is not None and data.title.strip():
        assessment.title = data.title.strip()
    if data.total_questions is not None:
        if data.total_questions <= 0:
            raise HTTPException(status_code=400, detail="Total questions must be greater than 0")
        assessment.total_questions = data.total_questions
    if data.passing_score is not None:
        if data.passing_score < 0 or data.passing_score > 100:
            raise HTTPException(status_code=400, detail="Passing score must be between 0 and 100")
        assessment.passing_score = data.passing_score
    if data.max_attempts is not None:
        if data.max_attempts < 0:
            raise HTTPException(status_code=400, detail="Maximum attempts cannot be negative (0 = unlimited)")
        assessment.max_attempts = data.max_attempts
    if data.time_limit_minutes is not None:
        if data.time_limit_minutes < 0:
            raise HTTPException(status_code=400, detail="Time limit cannot be negative")
        assessment.time_limit_minutes = data.time_limit_minutes

    db.commit()
    db.refresh(assessment)
    return {
        "message": "Assessment configuration updated successfully",
        "assessment": {
            "assessment_id": assessment.assessment_id,
            "title": assessment.title,
            "max_attempts": assessment.max_attempts,
            "passing_score": assessment.passing_score,
            "total_questions": assessment.total_questions,
            "time_limit_minutes": assessment.time_limit_minutes
        }
    }


@router.delete("/assessments/{assessment_id}", dependencies=[Depends(require_any_role(["INSTRUCTOR", "ADMIN"]))])
def delete_assessment(
    assessment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Safely delete or archive an assessment.
    If historical learner attempts exist, soft-deactivates (is_active = False) to preserve learner history.
    """
    assessment = db.query(CourseAssessment).filter(
        CourseAssessment.assessment_id == assessment_id
    ).first()
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")

    if current_user.role == "INSTRUCTOR":
        course = db.query(Course).filter(Course.course_id == assessment.course_id).first()
        if course and course.instructor_id != current_user.user_id:
            raise HTTPException(status_code=403, detail="You can only delete assessments for your own courses")

    # Check for historical learner attempts
    attempt_count = db.query(AssessmentAttempt).filter(
        AssessmentAttempt.assessment_id == assessment_id
    ).count()

    if attempt_count > 0:
        # Soft-deactivate to safely preserve historical attempts and learner certifications
        assessment.is_active = False
        db.commit()
        return {
            "message": f"Assessment has {attempt_count} learner attempt(s). It has been safely archived to protect learner history.",
            "action": "archived",
            "assessment_id": assessment_id
        }
    else:
        # Safe to hard-delete questions and assessment
        db.query(AssessmentQuestion).filter(
            AssessmentQuestion.assessment_id == assessment_id
        ).delete(synchronize_session=False)

        db.delete(assessment)
        db.commit()
        return {
            "message": "Assessment deleted successfully",
            "action": "deleted",
            "assessment_id": assessment_id
        }


@router.post("/assessments/{assessment_id}/questions", dependencies=[Depends(require_any_role(["INSTRUCTOR", "ADMIN"]))])
def add_assessment_question(
    assessment_id: int,
    data: QuestionCreateSchema,
    db: Session = Depends(get_db)
):
    """Add a sign question to an assessment."""
    assessment = db.query(CourseAssessment).filter(
        CourseAssessment.assessment_id == assessment_id
    ).first()
    if not assessment:
        raise HTTPException(status_code=404, detail="Assessment not found")

    question = AssessmentQuestion(
        assessment_id=assessment_id,
        sign_letter=data.sign_letter.strip().upper(),
        order_index=data.order_index
    )
    db.add(question)
    db.commit()
    db.refresh(question)
    return {"message": "Question added", "question_id": question.question_id}


@router.delete("/assessments/{assessment_id}/questions/{question_id}", dependencies=[Depends(require_any_role(["INSTRUCTOR", "ADMIN"]))])
def delete_assessment_question(
    assessment_id: int,
    question_id: int,
    db: Session = Depends(get_db)
):
    """Remove a question from an assessment.
    Deletes associated historical answers first to avoid FK constraint violations.
    Historical answer meaning is preserved via expected_sign / predicted_sign text fields.
    """
    question = db.query(AssessmentQuestion).filter(
        AssessmentQuestion.question_id == question_id,
        AssessmentQuestion.assessment_id == assessment_id
    ).first()
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")

    # Delete FK child rows (assessment_answers) first to avoid constraint violation
    from backend.app.models.assessment_answer import AssessmentAnswer
    db.query(AssessmentAnswer).filter(
        AssessmentAnswer.question_id == question_id
    ).delete(synchronize_session=False)

    db.delete(question)
    db.commit()
    return {"message": "Question deleted successfully"}


@router.get("/reports", dependencies=[Depends(require_any_role(["INSTRUCTOR", "ADMIN"]))])
def instructor_reports(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Role-scoped performance reports for instructor's courses."""
    from sqlalchemy import func

    if current_user.role == "ADMIN":
        courses = db.query(Course).all()
    else:
        courses = db.query(Course).filter(Course.instructor_id == current_user.user_id).all()

    course_ids = [c.course_id for c in courses]

    if not course_ids:
        return {
            "total_courses": 0,
            "total_enrollments": 0,
            "completed_enrollments": 0,
            "total_assessment_attempts": 0,
            "passed_assessments": 0,
            "certificates_issued": 0,
            "course_breakdown": []
        }

    total_enrollments = db.query(CourseEnrollment).filter(
        CourseEnrollment.course_id.in_(course_ids)
    ).count()

    completed_enrollments = db.query(CourseEnrollment).filter(
        CourseEnrollment.course_id.in_(course_ids),
        CourseEnrollment.status == "COMPLETED"
    ).count()

    total_attempts = db.query(AssessmentAttempt).filter(
        AssessmentAttempt.course_id.in_(course_ids)
    ).count()

    passed_attempts = db.query(AssessmentAttempt).filter(
        AssessmentAttempt.course_id.in_(course_ids),
        AssessmentAttempt.passed == True
    ).count()

    certs_issued = db.query(Certificate).filter(
        Certificate.course_id.in_(course_ids)
    ).count()

    course_breakdown = []
    for c in courses:
        enrolls = db.query(CourseEnrollment).filter(
            CourseEnrollment.course_id == c.course_id
        ).count()
        completed = db.query(CourseEnrollment).filter(
            CourseEnrollment.course_id == c.course_id,
            CourseEnrollment.status == "COMPLETED"
        ).count()
        attempts = db.query(AssessmentAttempt).filter(
            AssessmentAttempt.course_id == c.course_id
        ).count()
        certs = db.query(Certificate).filter(
            Certificate.course_id == c.course_id
        ).count()

        avg_score = db.query(func.avg(AssessmentAttempt.score_percentage)).filter(
            AssessmentAttempt.course_id == c.course_id,
            AssessmentAttempt.status == "COMPLETED"
        ).scalar()

        course_breakdown.append({
            "course_id": c.course_id,
            "title": c.title,
            "difficulty": c.difficulty,
            "enrollments": enrolls,
            "completions": completed,
            "assessment_attempts": attempts,
            "certificates": certs,
            "average_score": round(float(avg_score or 0), 1)
        })

    return {
        "total_courses": len(courses),
        "total_enrollments": total_enrollments,
        "completed_enrollments": completed_enrollments,
        "total_assessment_attempts": total_attempts,
        "passed_assessments": passed_attempts,
        "certificates_issued": certs_issued,
        "course_breakdown": course_breakdown
    }
