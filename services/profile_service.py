"""
Learner profile + practice-queue logic.

This is your original scripts/learner_profile.py, translated from
"read/write one shared JSON file" to "read/write this user's rows in the
database." The recommendation logic itself (priority order: revision needed
-> confused pairs -> low mastery -> low confidence -> unpracticed) is
unchanged — it was good logic, it just needed a real backing store.

scripts/learner_profile.py still works standalone if you want it for local
CLI experiments; the API now uses this module instead.
"""
from datetime import datetime, timezone
from typing import Dict, List

from sqlalchemy.orm import Session

from models import LearnerProfile, AlphabetStat

ALPHABET = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")


def get_or_create_profile(db: Session, user_id: int) -> LearnerProfile:
    profile = db.query(LearnerProfile).filter(LearnerProfile.user_id == user_id).first()
    if not profile:
        profile = LearnerProfile(user_id=user_id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


def start_session(db: Session, user_id: int) -> LearnerProfile:
    profile = get_or_create_profile(db, user_id)
    profile.total_practice_sessions += 1
    db.commit()
    db.refresh(profile)
    return profile


def update_profile(
    db: Session, user_id: int, expected: str, is_correct: bool, confidence: float
) -> LearnerProfile:
    profile = get_or_create_profile(db, user_id)
    profile.total_attempts += 1

    stat = next((s for s in profile.alphabet_stats if s.letter == expected), None)
    if not stat:
        stat = AlphabetStat(profile_id=profile.id, letter=expected)
        db.add(stat)
        db.flush()  # so stat.attempts below starts from a real row, not None

    stat.attempts += 1
    prev_total = stat.avg_confidence * (stat.attempts - 1)
    stat.avg_confidence = round((prev_total + confidence) / stat.attempts, 4)
    stat.last_practiced = datetime.now(timezone.utc)

    if is_correct:
        stat.correct += 1
        stat.consecutive_correct += 1
        stat.consecutive_incorrect = 0
    else:
        stat.consecutive_incorrect += 1
        stat.consecutive_correct = 0

    db.commit()
    db.refresh(profile)
    return profile


def generate_practice_queue(db: Session, user_id: int, error_insights: Dict) -> List[Dict]:
    """Same priority order as the original: revision needed > confused pairs >
    low mastery / low confidence > unpracticed letters. Returns top 5."""
    profile = get_or_create_profile(db, user_id)
    queue: List[Dict] = []

    for letter in error_insights.get("immediate_revision_required", []):
        queue.append({"letter": letter, "reason": "High error rate. Immediate revision required."})

    confused = error_insights.get("frequently_confused_pairs", {})
    for pair in confused:
        target = pair.split(" -> ")[0]
        if not any(q["letter"] == target for q in queue):
            queue.append({"letter": target, "reason": f"Frequently confused with '{pair.split(' -> ')[1]}'."})

    for stat in profile.alphabet_stats:
        mastery = stat.correct / stat.attempts if stat.attempts > 0 else 0
        if mastery < 0.6 and not any(q["letter"] == stat.letter for q in queue):
            queue.append({"letter": stat.letter, "reason": "Low overall mastery level."})
        elif (
            stat.avg_confidence < 0.7
            and stat.correct > 0
            and not any(q["letter"] == stat.letter for q in queue)
        ):
            queue.append({"letter": stat.letter, "reason": "Correct, but AI confidence remains low."})

    practiced_letters = {s.letter for s in profile.alphabet_stats}
    for letter in ALPHABET:
        if len(queue) >= 5:
            break
        if letter not in practiced_letters:
            queue.append({"letter": letter, "reason": "Not practiced recently."})

    return queue[:5]


def profile_to_dict(profile: LearnerProfile) -> Dict:
    """Serializes a LearnerProfile ORM object into the same shape the old
    learner_profile.json used, so the frontend doesn't need to change."""
    return {
        "total_practice_sessions": profile.total_practice_sessions,
        "total_attempts": profile.total_attempts,
        "alphabet_stats": {
            s.letter: {
                "attempts": s.attempts,
                "correct": s.correct,
                "consecutive_correct": s.consecutive_correct,
                "consecutive_incorrect": s.consecutive_incorrect,
                "avg_confidence": s.avg_confidence,
                "last_practiced": s.last_practiced.isoformat() if s.last_practiced else None,
            }
            for s in profile.alphabet_stats
        },
    }
