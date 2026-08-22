"""
Course & Lesson Management (spec Module 3).

Progress is computed from AlphabetStat rows that already exist from the
assessment flow — a lesson's "target_letters" are just a named subset of the
alphabet, so "how much of this lesson is done" reuses the same mastery data
the free-practice recommendation queue uses. No separate progress table
needed.
"""
from typing import List, Optional

from sqlalchemy.orm import Session

from models import Course, Lesson, Enrollment, AlphabetStat, LearnerProfile

MASTERY_THRESHOLD = 0.6  # consistent with services/profile_service.py


def create_course(db: Session, title: str, description: str, category, creator_id: int) -> Course:
    course = Course(title=title, description=description, category=category, created_by=creator_id)
    db.add(course)
    db.commit()
    db.refresh(course)
    return course


def add_lesson(db: Session, course_id: int, title: str, description: str, order_index: int, target_letters: str) -> Lesson:
    lesson = Lesson(
        course_id=course_id, title=title, description=description,
        order_index=order_index, target_letters=target_letters,
    )
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


def list_courses(db: Session, published_only: bool = True) -> List[Course]:
    query = db.query(Course)
    if published_only:
        query = query.filter(Course.is_published == True)  # noqa: E712
    return query.order_by(Course.created_at.desc()).all()


def get_course(db: Session, course_id: int) -> Optional[Course]:
    return db.query(Course).filter(Course.id == course_id).first()


def get_lesson(db: Session, lesson_id: int) -> Optional[Lesson]:
    return db.query(Lesson).filter(Lesson.id == lesson_id).first()


def enroll_user(db: Session, user_id: int, course_id: int) -> Enrollment:
    existing = (
        db.query(Enrollment)
        .filter(Enrollment.user_id == user_id, Enrollment.course_id == course_id)
        .first()
    )
    if existing:
        return existing  # idempotent — enrolling twice just returns the existing enrollment

    enrollment = Enrollment(user_id=user_id, course_id=course_id)
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)
    return enrollment


def list_my_enrollments(db: Session, user_id: int) -> List[Enrollment]:
    return db.query(Enrollment).filter(Enrollment.user_id == user_id).all()


def _mastered_letters_for_user(db: Session, user_id: int, letters: List[str]) -> List[str]:
    profile = db.query(LearnerProfile).filter(LearnerProfile.user_id == user_id).first()
    if not profile:
        return []
    stats = {s.letter: s for s in profile.alphabet_stats if s.letter in letters}
    mastered = []
    for letter in letters:
        stat = stats.get(letter)
        if stat and stat.attempts > 0 and (stat.correct / stat.attempts) >= MASTERY_THRESHOLD:
            mastered.append(letter)
    return mastered


def compute_lesson_progress(db: Session, user_id: int, lesson: Lesson) -> dict:
    target = [l for l in lesson.target_letters.split(",") if l]
    mastered = _mastered_letters_for_user(db, user_id, target)
    percent = round(100 * len(mastered) / len(target), 1) if target else 0.0
    return {
        "lesson_id": lesson.id,
        "title": lesson.title,
        "target_letters": target,
        "mastered_letters": mastered,
        "percent_complete": percent,
    }


def compute_course_progress(db: Session, user_id: int, course: Course) -> dict:
    lesson_progress = [compute_lesson_progress(db, user_id, lesson) for lesson in course.lessons]
    overall = (
        round(sum(lp["percent_complete"] for lp in lesson_progress) / len(lesson_progress), 1)
        if lesson_progress else 0.0
    )
    return {"lessons": lesson_progress, "overall_percent_complete": overall}


def next_letter_in_lesson(db: Session, user_id: int, lesson: Lesson) -> Optional[str]:
    """Which letter from this lesson should the learner practice next?
    First not-yet-mastered letter, in the lesson's defined order. None means
    the lesson is fully mastered."""
    target = [l for l in lesson.target_letters.split(",") if l]
    mastered = set(_mastered_letters_for_user(db, user_id, target))
    for letter in target:
        if letter not in mastered:
            return letter
    return None
