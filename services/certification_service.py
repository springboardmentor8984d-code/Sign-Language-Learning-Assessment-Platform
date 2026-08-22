"""
Assessment & Certification (spec Module 9).

A "course assessment" tests every letter across all of a course's lessons
(not scoped to one lesson like practice mode), scores it, and issues a
Certificate if the score crosses CERTIFICATION_THRESHOLD. Reuses the same
AlphabetStat mastery data as practice/courses — no separate test-taking
infrastructure needed.
"""
from typing import Dict, List, Optional
from sqlalchemy.orm import Session

from models import Course, Certificate, LearnerProfile

CERTIFICATION_THRESHOLD = 0.75  # 75% overall accuracy across the course's letters


def course_letters(course: Course) -> List[str]:
    letters = set()
    for lesson in course.lessons:
        letters.update(lesson.target_letters.split(","))
    return sorted(l for l in letters if l)


def compute_assessment_score(db: Session, user_id: int, course: Course) -> Dict:
    letters = course_letters(course)
    profile = db.query(LearnerProfile).filter(LearnerProfile.user_id == user_id).first()
    stats = {s.letter: s for s in profile.alphabet_stats} if profile else {}

    per_letter = []
    total_correct, total_attempts = 0, 0
    for letter in letters:
        stat = stats.get(letter)
        attempts = stat.attempts if stat else 0
        correct = stat.correct if stat else 0
        total_attempts += attempts
        total_correct += correct
        per_letter.append({
            "letter": letter,
            "attempts": attempts,
            "correct": correct,
            "accuracy": round(correct / attempts, 2) if attempts else 0.0,
        })

    overall = round(100 * total_correct / total_attempts, 1) if total_attempts else 0.0
    return {
        "course_id": course.id,
        "course_title": course.title,
        "letters": per_letter,
        "overall_score_percent": overall,
        "passed": overall >= CERTIFICATION_THRESHOLD * 100,
        "threshold_percent": CERTIFICATION_THRESHOLD * 100,
    }


def issue_certificate_if_passed(db: Session, user_id: int, course: Course) -> Optional[Certificate]:
    result = compute_assessment_score(db, user_id, course)
    if not result["passed"]:
        return None

    existing = (
        db.query(Certificate)
        .filter(Certificate.user_id == user_id, Certificate.course_id == course.id)
        .first()
    )
    if existing:
        existing.score_percent = result["overall_score_percent"]  # keep latest score
        db.commit()
        db.refresh(existing)
        return existing

    cert = Certificate(user_id=user_id, course_id=course.id, score_percent=result["overall_score_percent"])
    db.add(cert)
    db.commit()
    db.refresh(cert)
    return cert


def list_my_certificates(db: Session, user_id: int) -> List[Certificate]:
    return db.query(Certificate).filter(Certificate.user_id == user_id).all()
