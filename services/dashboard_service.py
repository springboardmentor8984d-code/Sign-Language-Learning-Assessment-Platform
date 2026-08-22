"""
Dashboard & Analytics (spec Module 11).

Each role sees a genuinely different slice, not the same data re-skinned:
  - Learner: their own profile, insights, and course progress
  - Instructor: only learners enrolled in courses THEY created (ownership-scoped)
  - Accessibility Trainer: platform-wide learner engagement (not course-scoped
    — this role monitors overall progress, not a specific class)
  - Admin: platform totals + user list
"""
from sqlalchemy.orm import Session

from models import User, UserRole, Course, AssessmentRecord
from services import profile_service, insight_service, course_service


def learner_dashboard(db: Session, user_id: int) -> dict:
    profile = profile_service.get_or_create_profile(db, user_id)
    insights = insight_service.generate_insights(db, user_id)

    courses = []
    for enrollment in course_service.list_my_enrollments(db, user_id):
        progress = course_service.compute_course_progress(db, user_id, enrollment.course)
        courses.append({
            "course_id": enrollment.course.id,
            "title": enrollment.course.title,
            "category": enrollment.course.category.value,
            **progress,
        })

    return {
        "profile": profile_service.profile_to_dict(profile),
        "insights": insights,
        "courses": courses,
    }


def instructor_dashboard(db: Session, instructor_id: int) -> dict:
    courses = db.query(Course).filter(Course.created_by == instructor_id).all()
    course_rows = []
    for course in courses:
        learner_rows = []
        for enrollment in course.enrollments:
            progress = course_service.compute_course_progress(db, enrollment.user_id, course)
            learner_rows.append({
                "user_id": enrollment.user_id,
                "full_name": enrollment.user.full_name,
                "email": enrollment.user.email,
                "overall_percent_complete": progress["overall_percent_complete"],
            })
        course_rows.append({
            "course_id": course.id,
            "title": course.title,
            "lesson_count": len(course.lessons),
            "enrolled_count": len(course.enrollments),
            "learners": learner_rows,
        })
    return {"courses": course_rows}


def accessibility_trainer_dashboard(db: Session) -> dict:
    """Platform-wide learner engagement — not scoped to any one course."""
    learners = db.query(User).filter(User.role == UserRole.learner).all()
    rows = []
    for learner in learners:
        if not learner.profile:
            continue
        insights = insight_service.generate_insights(db, learner.id)
        rows.append({
            "user_id": learner.id,
            "full_name": learner.full_name,
            "email": learner.email,
            "total_practice_sessions": learner.profile.total_practice_sessions,
            "total_attempts": learner.profile.total_attempts,
            "letters_needing_revision": insights["immediate_revision_required"],
        })
    return {"learners": rows}


def admin_dashboard(db: Session) -> dict:
    users_by_role = {
        role.value: db.query(User).filter(User.role == role).count() for role in UserRole
    }
    return {
        "total_users": db.query(User).count(),
        "users_by_role": users_by_role,
        "total_courses": db.query(Course).count(),
        "total_assessment_attempts": db.query(AssessmentRecord).count(),
    }
