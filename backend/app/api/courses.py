from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

from app.db.session import get_db
from app.models.course import Course, Module, Lesson, Enrollment, DifficultyLevel, SignType

router = APIRouter()

# Pydantic Schemas
class LessonCreate(BaseModel):
    title: str
    content: Optional[str] = None
    sign_type: SignType = SignType.LETTER
    target_sign: str
    order_index: int = 0

class ModuleCreate(BaseModel):
    title: str
    description: Optional[str] = None
    order_index: int = 0
    lessons: Optional[List[LessonCreate]] = None

class CourseCreate(BaseModel):
    title: str
    description: Optional[str] = None
    level: DifficultyLevel = DifficultyLevel.BEGINNER
    created_by_id: Optional[int] = None
    is_approved: Optional[bool] = False
    modules: Optional[List[ModuleCreate]] = None

class EnrollmentCreate(BaseModel):
    user_id: int
    course_id: int


@router.get("/")
def list_courses(user_id: Optional[int] = None, role: Optional[str] = None, db: Session = Depends(get_db)):
    query = db.query(Course).options(
        joinedload(Course.modules).joinedload(Module.lessons),
        joinedload(Course.enrollments)
    )
    
    if role == "Learner":
        query = query.filter(Course.is_approved == True)
    elif role in ("Instructor", "Trainer") and user_id is not None:
        query = query.filter((Course.is_approved == True) | (Course.created_by_id == user_id))
        
    courses = query.all()

    result = []
    for c in courses:
        total_lessons = sum(len(m.lessons) for m in c.modules)
        enrolled_count = len(c.enrollments)
        result.append({
            "id": c.id,
            "title": c.title,
            "description": c.description,
            "level": c.level.value if hasattr(c.level, 'value') else c.level,
            "created_by_id": c.created_by_id,
            "is_approved": c.is_approved,
            "created_at": c.created_at.isoformat() if c.created_at else None,
            "modules_count": len(c.modules),
            "lessons_count": total_lessons,
            "enrolled_count": enrolled_count,
            "modules": [
                {
                    "id": m.id,
                    "title": m.title,
                    "description": m.description,
                    "order_index": m.order_index,
                    "lessons": [
                        {
                            "id": l.id,
                            "title": l.title,
                            "content": l.content,
                            "sign_type": l.sign_type.value if hasattr(l.sign_type, 'value') else l.sign_type,
                            "target_sign": l.target_sign,
                            "order_index": l.order_index
                        } for l in m.lessons
                    ]
                } for m in c.modules
            ]
        })
    return result


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_course(course_in: CourseCreate, db: Session = Depends(get_db)):
    course = Course(
        title=course_in.title,
        description=course_in.description,
        level=course_in.level,
        created_by_id=course_in.created_by_id,
        is_approved=course_in.is_approved or False
    )
    db.add(course)
    db.flush()

    if course_in.modules:
        for mod_in in course_in.modules:
            module = Module(
                course_id=course.id,
                title=mod_in.title,
                description=mod_in.description,
                order_index=mod_in.order_index
            )
            db.add(module)
            db.flush()

            if mod_in.lessons:
                for les_in in mod_in.lessons:
                    lesson = Lesson(
                        module_id=module.id,
                        title=les_in.title,
                        content=les_in.content,
                        sign_type=les_in.sign_type,
                        target_sign=les_in.target_sign,
                        order_index=les_in.order_index
                    )
                    db.add(lesson)

    db.commit()
    db.refresh(course)
    
    # Write a notification to all Admins when an Instructor or Trainer creates a course (pending approval)
    if not course.is_approved and course.created_by_id:
        from app.models.course import Notification
        from app.db.models import User, Profile
        # Get creator name
        profile = db.query(Profile).filter(Profile.user_id == course.created_by_id).first()
        creator_name = f"{profile.first_name} {profile.last_name}" if profile else "Instructor/Trainer"
        
        admins = db.query(User).filter(User.role == "Admin").all()
        for admin in admins:
            admin_note = Notification(
                user_id=admin.id,
                title="New Course Pending Approval 📝",
                message=f"{creator_name} created course '{course.title}'. Review and approve it in the Admin Control Center.",
                category="PENDING_APPROVAL"
            )
            db.add(admin_note)
        db.commit()

    return {
        "id": course.id,
        "title": course.title,
        "description": course.description,
        "level": course.level.value if hasattr(course.level, 'value') else course.level,
        "created_by_id": course.created_by_id,
        "is_approved": course.is_approved,
        "message": "Course created successfully."
    }


@router.post("/{course_id}/modules", status_code=status.HTTP_201_CREATED)
def create_module(course_id: int, module_in: ModuleCreate, db: Session = Depends(get_db)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    module = Module(
        course_id=course_id,
        title=module_in.title,
        description=module_in.description,
        order_index=module_in.order_index
    )
    db.add(module)
    db.commit()
    db.refresh(module)
    return module


@router.post("/modules/{module_id}/lessons", status_code=status.HTTP_201_CREATED)
def create_lesson(module_id: int, lesson_in: LessonCreate, db: Session = Depends(get_db)):
    module = db.query(Module).filter(Module.id == module_id).first()
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")
    lesson = Lesson(
        module_id=module_id,
        title=lesson_in.title,
        content=lesson_in.content,
        sign_type=lesson_in.sign_type,
        target_sign=lesson_in.target_sign,
        order_index=lesson_in.order_index
    )
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


@router.post("/enroll", status_code=status.HTTP_201_CREATED)
def enroll_user(enrollment_in: EnrollmentCreate, db: Session = Depends(get_db)):
    existing = db.query(Enrollment).filter(
        Enrollment.user_id == enrollment_in.user_id,
        Enrollment.course_id == enrollment_in.course_id
    ).first()
    if existing:
        return existing
    enrollment = Enrollment(
        user_id=enrollment_in.user_id,
        course_id=enrollment_in.course_id,
        progress_percent=0.0
    )
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)
    return enrollment


@router.get("/user/{user_id}/enrollments")
def get_user_enrollments(user_id: int, db: Session = Depends(get_db)):
    enrollments = db.query(Enrollment).filter(Enrollment.user_id == user_id).all()
    result = []
    for e in enrollments:
        c = e.course
        result.append({
            "enrollment_id": e.id,
            "course_id": e.course_id,
            "title": c.title if c else "Unknown Course",
            "progress_percent": e.progress_percent,
            "is_completed": e.is_completed,
            "enrolled_at": e.enrolled_at.isoformat() if e.enrolled_at else None
        })
    return result


class ProgressUpdate(BaseModel):
    user_id: int
    course_id: int
    progress_percent: float
    is_completed: bool

@router.post("/enroll/update-progress")
def update_progress_by_ids(update_in: ProgressUpdate, db: Session = Depends(get_db)):
    enrollment = db.query(Enrollment).filter(
        Enrollment.user_id == update_in.user_id,
        Enrollment.course_id == update_in.course_id
    ).first()
    if not enrollment:
        enrollment = Enrollment(
            user_id=update_in.user_id,
            course_id=update_in.course_id,
            progress_percent=update_in.progress_percent,
            is_completed=update_in.is_completed,
            enrolled_at=datetime.utcnow()
        )
        db.add(enrollment)
    else:
        enrollment.progress_percent = update_in.progress_percent
        enrollment.is_completed = update_in.is_completed
        if update_in.is_completed:
            enrollment.completed_at = datetime.utcnow()
    db.commit()
    db.refresh(enrollment)
    return enrollment


@router.post("/{course_id}/approve")
def approve_course(course_id: int, db: Session = Depends(get_db)):
    from app.models.course import Notification
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    course.is_approved = True
    
    # Write notification to creator
    if course.created_by_id:
        creator_note = Notification(
            user_id=course.created_by_id,
            title="Course Approved & Published! 🎉",
            message=f"Your course '{course.title}' has been approved by the Admin and is now live in the catalog.",
            category="COURSE_APPROVED"
        )
        db.add(creator_note)
        
    # Write notification to learners
    # Find all learners (users with role "Learner")
    from app.db.models import User
    learners = db.query(User).filter(User.role == "Learner").all()
    for learner in learners:
        learner_note = Notification(
            user_id=learner.id,
            title="New Course Published! 📚",
            message=f"A new course '{course.title}' is now available. Start learning today!",
            category="COURSE_UPDATE"
        )
        db.add(learner_note)
        
    db.commit()
    db.refresh(course)
    return {"message": f"Course '{course.title}' approved successfully.", "course_id": course.id}
