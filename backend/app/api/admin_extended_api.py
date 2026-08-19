from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional

from backend.app.database.session import get_db
from backend.app.core.dependencies import get_current_user
from backend.app.core.roles import require_role
from backend.app.core.security import hash_password
from backend.app.models.user import User
from backend.app.models.course import Course
from backend.app.models.course_enrollment import CourseEnrollment
from backend.app.models.assessment_attempt import AssessmentAttempt
from backend.app.models.assessment_answer import AssessmentAnswer
from backend.app.models.certificate import Certificate
from backend.app.models.practice_session import PracticeSession
from backend.app.models.practice_attempt import PracticeAttempt
from backend.app.models.lesson_completion import LessonCompletion
from backend.app.models.notification import Notification
from backend.app.models.learner_profile import LearnerProfile
from backend.app.models.progress import Progress

router = APIRouter(
    prefix="/admin",
    tags=["Admin Management"]
)


class UserCreateAdminSchema(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    role: str = "LEARNER"


class UserRoleUpdateSchema(BaseModel):
    role: str


class UserUpdateAdminSchema(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    role: Optional[str] = None


@router.get("/users", dependencies=[Depends(require_role("ADMIN"))])
def get_all_users(
    role: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """List all platform users with optional role filtering."""
    query = db.query(User)
    if role:
        query = query.filter(User.role == role.upper())

    users = query.order_by(User.created_at.desc()).all()

    return [
        {
            "user_id": u.user_id,
            "full_name": u.full_name,
            "email": u.email,
            "role": u.role,
            "created_at": u.created_at.isoformat() if u.created_at else None
        } for u in users
    ]


@router.post("/users", dependencies=[Depends(require_role("ADMIN"))])
def create_privileged_user(
    data: UserCreateAdminSchema,
    db: Session = Depends(get_db)
):
    """Admin-controlled user creation (supports INSTRUCTOR, ACCESSIBILITY_TRAINER, ADMIN, LEARNER)."""
    valid_roles = {"LEARNER", "INSTRUCTOR", "ACCESSIBILITY_TRAINER", "ADMIN"}
    role_upper = data.role.upper()
    if role_upper not in valid_roles:
        raise HTTPException(status_code=400, detail=f"Invalid role '{data.role}'. Must be one of {valid_roles}")

    existing = db.query(User).filter(User.email == data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="User with this email already exists")

    new_user = User(
        full_name=data.full_name,
        email=data.email,
        password_hash=hash_password(data.password),
        role=role_upper
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "message": f"User created with role {role_upper}",
        "user_id": new_user.user_id,
        "email": new_user.email,
        "role": new_user.role
    }


@router.put("/users/{user_id}", dependencies=[Depends(require_role("ADMIN"))])
def update_user_account(
    user_id: int,
    data: UserUpdateAdminSchema,
    db: Session = Depends(get_db)
):
    """Admin updates full user information (Name, Email, Password, Role)."""
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if data.full_name is not None and data.full_name.strip():
        user.full_name = data.full_name.strip()

    if data.email is not None and data.email.strip():
        new_email = data.email.strip()
        existing = db.query(User).filter(User.email == new_email, User.user_id != user_id).first()
        if existing:
            raise HTTPException(status_code=400, detail="Another user already has this email address")
        user.email = new_email

    if data.role is not None:
        valid_roles = {"LEARNER", "INSTRUCTOR", "ACCESSIBILITY_TRAINER", "ADMIN"}
        role_upper = data.role.upper()
        if role_upper not in valid_roles:
            raise HTTPException(status_code=400, detail=f"Invalid role '{data.role}'. Must be one of {valid_roles}")
        user.role = role_upper

    if data.password is not None and data.password.strip():
        user.password_hash = hash_password(data.password.strip())

    db.commit()
    db.refresh(user)

    return {
        "message": f"User {user.email} updated successfully",
        "user": {
            "user_id": user.user_id,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role
        }
    }


@router.put("/users/{user_id}/role", dependencies=[Depends(require_role("ADMIN"))])
def update_user_role(
    user_id: int,
    data: UserRoleUpdateSchema,
    db: Session = Depends(get_db)
):
    """Update user role (Admin only)."""
    valid_roles = {"LEARNER", "INSTRUCTOR", "ACCESSIBILITY_TRAINER", "ADMIN"}
    role_upper = data.role.upper()
    if role_upper not in valid_roles:
        raise HTTPException(status_code=400, detail=f"Invalid role '{data.role}'")

    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.role = role_upper
    db.commit()

    return {"message": f"User {user.email} updated to role {role_upper}"}



@router.get("/stats", dependencies=[Depends(require_role("ADMIN"))])
def get_platform_stats(db: Session = Depends(get_db)):
    """Platform-wide summary statistics for Admin dashboard."""
    total_users = db.query(User).count()
    learners_count = db.query(User).filter(User.role == "LEARNER").count()
    instructors_count = db.query(User).filter(User.role == "INSTRUCTOR").count()
    trainers_count = db.query(User).filter(User.role == "ACCESSIBILITY_TRAINER").count()
    admins_count = db.query(User).filter(User.role == "ADMIN").count()

    total_courses = db.query(Course).count()
    total_enrollments = db.query(CourseEnrollment).count()
    completed_enrollments = db.query(CourseEnrollment).filter(CourseEnrollment.status == "COMPLETED").count()

    total_practice_sessions = db.query(PracticeSession).count()
    total_practice_attempts = db.query(PracticeAttempt).count()

    total_assessment_attempts = db.query(AssessmentAttempt).count()
    total_certificates = db.query(Certificate).count()

    return {
        "total_users": total_users,
        "users_by_role": {
            "LEARNER": learners_count,
            "INSTRUCTOR": instructors_count,
            "ACCESSIBILITY_TRAINER": trainers_count,
            "ADMIN": admins_count
        },
        "total_courses": total_courses,
        "total_enrollments": total_enrollments,
        "completed_courses": completed_enrollments,
        "total_practice_sessions": total_practice_sessions,
        "total_practice_attempts": total_practice_attempts,
        "total_assessment_attempts": total_assessment_attempts,
        "total_certificates_issued": total_certificates
    }


@router.delete("/users/{user_id}", dependencies=[Depends(require_role("ADMIN"))])
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Safely delete a user account (Admin only).
    Removes all dependent records first to avoid FK constraint failures.
    Prevents self-deletion.
    """
    # Prevent self-deletion
    if current_user.user_id == user_id:
        raise HTTPException(
            status_code=400,
            detail="You cannot delete your own administrator account."
        )

    target_user = db.query(User).filter(User.user_id == user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")

    deleted_name = target_user.full_name
    deleted_email = target_user.email
    deleted_role = target_user.role

    try:
        # 1. Delete assessment answers for this user's attempts
        user_attempt_ids = [
            a.attempt_id for a in db.query(AssessmentAttempt.attempt_id).filter(
                AssessmentAttempt.user_id == user_id
            ).all()
        ]
        if user_attempt_ids:
            db.query(AssessmentAnswer).filter(
                AssessmentAnswer.attempt_id.in_(user_attempt_ids)
            ).delete(synchronize_session=False)

        # 2. Delete assessment attempts
        db.query(AssessmentAttempt).filter(
            AssessmentAttempt.user_id == user_id
        ).delete(synchronize_session=False)

        # 3. Delete certificates
        db.query(Certificate).filter(
            Certificate.user_id == user_id
        ).delete(synchronize_session=False)

        # 4. Delete practice attempts from user's sessions
        user_session_ids = [
            s.session_id for s in db.query(PracticeSession.session_id).filter(
                PracticeSession.user_id == user_id
            ).all()
        ]
        if user_session_ids:
            db.query(PracticeAttempt).filter(
                PracticeAttempt.session_id.in_(user_session_ids)
            ).delete(synchronize_session=False)

        # 5. Delete practice sessions
        db.query(PracticeSession).filter(
            PracticeSession.user_id == user_id
        ).delete(synchronize_session=False)

        # 6. Delete lesson completions
        db.query(LessonCompletion).filter(
            LessonCompletion.user_id == user_id
        ).delete(synchronize_session=False)

        # 7. Delete course enrollments
        db.query(CourseEnrollment).filter(
            CourseEnrollment.user_id == user_id
        ).delete(synchronize_session=False)

        # 8. Delete notifications
        db.query(Notification).filter(
            Notification.user_id == user_id
        ).delete(synchronize_session=False)

        # 9. Delete learner profile
        db.query(LearnerProfile).filter(
            LearnerProfile.user_id == user_id
        ).delete(synchronize_session=False)

        # 10. Delete progress records
        db.query(Progress).filter(
            Progress.user_id == user_id
        ).delete(synchronize_session=False)

        # 11. Finally delete the user
        db.delete(target_user)
        db.commit()

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete user: {str(e)}"
        )

    return {
        "message": f"User '{deleted_name}' ({deleted_email}) with role {deleted_role} has been deleted successfully.",
        "user_id": user_id
    }


@router.get("/reports", dependencies=[Depends(require_role("ADMIN"))])
def get_platform_reports(db: Session = Depends(get_db)):
    """Comprehensive platform-wide report for Admin — pulls all real data from database."""
    from backend.app.models.certificate import Certificate
    from backend.app.models.practice_session import PracticeSession
    from backend.app.models.practice_attempt import PracticeAttempt
    from sqlalchemy import func

    # Users
    total_users = db.query(User).count()
    users_by_role = {
        "LEARNER": db.query(User).filter(User.role == "LEARNER").count(),
        "INSTRUCTOR": db.query(User).filter(User.role == "INSTRUCTOR").count(),
        "ACCESSIBILITY_TRAINER": db.query(User).filter(User.role == "ACCESSIBILITY_TRAINER").count(),
        "ADMIN": db.query(User).filter(User.role == "ADMIN").count(),
    }

    # Courses
    total_courses = db.query(Course).count()
    published_courses = db.query(Course).filter(Course.is_published == True).count()
    draft_courses = total_courses - published_courses

    # Enrollments
    total_enrollments = db.query(CourseEnrollment).count()
    completed_enrollments = db.query(CourseEnrollment).filter(CourseEnrollment.status == "COMPLETED").count()

    # Practice
    total_practice_sessions = db.query(PracticeSession).count()
    total_practice_attempts = db.query(PracticeAttempt).count()
    correct_attempts = db.query(PracticeAttempt).filter(PracticeAttempt.is_correct == True).count()
    overall_accuracy = round((correct_attempts / total_practice_attempts * 100), 1) if total_practice_attempts > 0 else 0.0

    avg_confidence_row = db.query(func.avg(PracticeAttempt.confidence)).scalar()
    avg_confidence = round(float(avg_confidence_row or 0) * 100, 1)

    # Assessments
    total_assessment_attempts = db.query(AssessmentAttempt).count()
    passed_assessments = db.query(AssessmentAttempt).filter(AssessmentAttempt.passed == True).count()

    # Certificates
    total_certificates = db.query(Certificate).count()
    cert_levels = {}
    for level in ["BEGINNER", "INTERMEDIATE", "ADVANCED", "PROFESSIONAL"]:
        cert_levels[level] = db.query(Certificate).filter(Certificate.cert_level == level).count()

    # Most practiced letters
    top_letters_rows = (
        db.query(PracticeAttempt.expected_sign, func.count(PracticeAttempt.attempt_id).label("cnt"))
        .filter(PracticeAttempt.expected_sign.isnot(None), PracticeAttempt.expected_sign != "")
        .group_by(PracticeAttempt.expected_sign)
        .order_by(func.count(PracticeAttempt.attempt_id).desc())
        .limit(10)
        .all()
    )
    most_practiced = [{"letter": r[0], "count": r[1]} for r in top_letters_rows if r[0]]

    # Most missed letters
    missed_rows = (
        db.query(PracticeAttempt.expected_sign, func.count(PracticeAttempt.attempt_id).label("cnt"))
        .filter(PracticeAttempt.is_correct == False, PracticeAttempt.expected_sign.isnot(None), PracticeAttempt.expected_sign != "")
        .group_by(PracticeAttempt.expected_sign)
        .order_by(func.count(PracticeAttempt.attempt_id).desc())
        .limit(10)
        .all()
    )
    most_missed = [{"letter": r[0], "count": r[1]} for r in missed_rows if r[0]]


    # Top enrolled courses
    top_courses_rows = (
        db.query(CourseEnrollment.course_id, func.count(CourseEnrollment.enrollment_id).label("cnt"))
        .group_by(CourseEnrollment.course_id)
        .order_by(func.count(CourseEnrollment.enrollment_id).desc())
        .limit(5)
        .all()
    )
    top_courses = []
    for cr in top_courses_rows:
        c = db.query(Course).filter(Course.course_id == cr[0]).first()
        if c:
            top_courses.append({"course_id": cr[0], "title": c.title, "enrollments": cr[1]})

    return {
        "total_users": total_users,
        "users_by_role": users_by_role,
        "total_courses": total_courses,
        "published_courses": published_courses,
        "draft_courses": draft_courses,
        "total_enrollments": total_enrollments,
        "completed_enrollments": completed_enrollments,
        "total_practice_sessions": total_practice_sessions,
        "total_practice_attempts": total_practice_attempts,
        "overall_accuracy": overall_accuracy,
        "average_confidence": avg_confidence,
        "total_assessment_attempts": total_assessment_attempts,
        "passed_assessments": passed_assessments,
        "total_certificates": total_certificates,
        "certificates_by_level": cert_levels,
        "most_practiced_letters": most_practiced,
        "most_missed_letters": most_missed,
        "top_enrolled_courses": top_courses
    }
