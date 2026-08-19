from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User, LearnerProfile
from app.models.course import Course, Module, Lesson, Sign
from app.schemas.schemas import CourseOut, ModuleOut, LessonOut, SignOut, UserOut, LearnerProfileOut, LearnerProfileUpdate

router = APIRouter(tags=["Courses & Profiles"])

@router.get("/users/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user

@router.get("/profiles/me", response_model=LearnerProfileOut)
def get_my_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(LearnerProfile).filter(LearnerProfile.user_id == current_user.id).first()
    if not profile:
        profile = LearnerProfile(user_id=current_user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile

@router.put("/profiles/me", response_model=LearnerProfileOut)
def update_my_profile(update_in: LearnerProfileUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(LearnerProfile).filter(LearnerProfile.user_id == current_user.id).first()
    if update_in.learning_level:
        profile.learning_level = update_in.learning_level
    if update_in.preferred_language:
        profile.preferred_language = update_in.preferred_language
    if update_in.bio is not None:
        profile.bio = update_in.bio
    if update_in.accessibility_needs is not None:
        profile.accessibility_needs = update_in.accessibility_needs
    db.commit()
    db.refresh(profile)
    return profile

@router.get("/courses", response_model=List[CourseOut])
def get_courses(db: Session = Depends(get_db)):
    return db.query(Course).order_by(Course.order_index).all()

@router.get("/courses/{course_id}", response_model=CourseOut)
def get_course(course_id: int, db: Session = Depends(get_db)):
    c = db.query(Course).filter(Course.id == course_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Course not found")
    return c

@router.get("/lessons/{lesson_id}", response_model=LessonOut)
def get_lesson(lesson_id: int, db: Session = Depends(get_db)):
    l = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not l:
        raise HTTPException(status_code=404, detail="Lesson not found")
    return l

@router.get("/signs/{sign_id}", response_model=SignOut)
def get_sign(sign_id: int, db: Session = Depends(get_db)):
    s = db.query(Sign).filter(Sign.id == sign_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Sign not found")
    return s
