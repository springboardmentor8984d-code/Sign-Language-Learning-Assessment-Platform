"""
seed_courses.py
------------------
Sprint 3 / Phase 14/15: reads app/content/alphabet_content.py (the
single authored source of A-Z lesson content, unchanged since Sprint
2) and the live model's real recognition capability
(app/content/recognition_support.py, also unchanged) and upserts the
"ASL Alphabet Fundamentals" course, its 4 modules, and all 26 lessons
into PostgreSQL, plus the 5 other SRS category placeholder courses.

Idempotent by construction: every write goes through
CourseRepository.upsert_course/upsert_module/upsert_lesson, which
match on primary key and UPDATE in place if the row already exists.
Run this script twice (or a hundred times) and you get the same 1
course + 4 modules + 26 lessons + 5 placeholder courses - never
duplicates. This is exactly what Phase 14 requires and is verified by
tests/test_seed_idempotency.py.

Usage:
    cd backend
    python scripts/seed_courses.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.content import alphabet_content  # noqa: E402
from app.content.recognition_support import is_recognition_available, reset_cache  # noqa: E402
from app.database.session import session_scope  # noqa: E402
from app.repositories.course_repository import CourseRepository  # noqa: E402
from app.schemas.course import RecognitionMode  # noqa: E402

ALPHABET_COURSE_ID = "asl-alphabet-fundamentals"

_PLACEHOLDER_COURSES = [
    {"id": "asl-intermediate-vocabulary", "slug": "asl-intermediate-vocabulary", "title": "Intermediate Sign Language",
     "description": "Coming in a future sprint.", "category": "Intermediate Sign Language", "difficulty": "Intermediate",
     "estimated_duration": "TBD", "is_active": False},
    {"id": "asl-advanced-vocabulary", "slug": "asl-advanced-vocabulary", "title": "Advanced Sign Language",
     "description": "Coming in a future sprint.", "category": "Advanced Sign Language", "difficulty": "Advanced",
     "estimated_duration": "TBD", "is_active": False},
    {"id": "asl-everyday-communication", "slug": "asl-everyday-communication", "title": "Everyday Communication",
     "description": "Coming in a future sprint.", "category": "Everyday Communication", "difficulty": "Beginner",
     "estimated_duration": "TBD", "is_active": False},
    {"id": "asl-educational-vocabulary", "slug": "asl-educational-vocabulary", "title": "Educational Vocabulary",
     "description": "Coming in a future sprint.", "category": "Educational Vocabulary", "difficulty": "Intermediate",
     "estimated_duration": "TBD", "is_active": False},
    {"id": "asl-professional-communication", "slug": "asl-professional-communication", "title": "Professional Communication",
     "description": "Coming in a future sprint.", "category": "Professional Communication", "difficulty": "Advanced",
     "estimated_duration": "TBD", "is_active": False},
]


def seed(db) -> dict:
    repo = CourseRepository(db)
    reset_cache()  # force a fresh read of the model's real classes_, not a stale cached value from a prior import

    repo.upsert_course(
        ALPHABET_COURSE_ID, slug=ALPHABET_COURSE_ID, title="ASL Alphabet Fundamentals",
        description="Learn to fingerspell the full ASL manual alphabet, A-Z, with live AI-assisted "
                    "practice for every letter the current model can genuinely recognize.",
        category="Beginner Sign Language", difficulty="Beginner", estimated_duration="3-5 hours",
        is_active=True,
        learning_objectives=[
            {"id": "alphabet-all", "description": "Form all 26 letters of the ASL manual alphabet."},
            {"id": "alphabet-practice", "description": "Get live feedback on every letter the AI model can assess."},
        ],
    )

    for m in alphabet_content.MODULES:
        repo.upsert_module(
            m["id"], course_id=ALPHABET_COURSE_ID, title=m["title"], description=m["description"],
            display_order=m["order"],
        )

    lesson_count = 0
    for order, letter, module_id, entry in alphabet_content.iter_letter_entries():
        mode = RecognitionMode(entry.get("mode", "static"))
        recognition_available = is_recognition_available(letter, mode.value)

        repo.upsert_lesson(
            order,
            module_id=module_id, slug=f"asl-letter-{letter.lower()}", sign=letter, title=f"Letter {letter}",
            description=entry["description"], meaning=f"The letter {letter} in the ASL manual alphabet.",
            instructions=entry["instructions"], difficulty="Beginner", content_type="fingerspelling_letter",
            recognition_mode=mode.value, recognition_available=recognition_available,
            model_label=letter if recognition_available else None,
            practice_enabled=(mode == RecognitionMode.static), display_order=order, is_active=True,
            learning_objectives=[
                {"id": f"{letter.lower()}-form", "description": f"Correctly form the hand-shape for '{letter}'."},
                {"id": f"{letter.lower()}-recognize", "description": f"Recognize '{letter}' when signed by someone else."},
            ],
            expected_fingers=entry.get("fingers", {}),
            media_available=False, image_url=None, video_url=None,
        )
        lesson_count += 1

    for placeholder in _PLACEHOLDER_COURSES:
        repo.upsert_course(placeholder["id"], **{k: v for k, v in placeholder.items() if k != "id"},
                           learning_objectives=[])

    return {
        "course_count": 1 + len(_PLACEHOLDER_COURSES),
        "module_count": len(alphabet_content.MODULES),
        "lesson_count": lesson_count,
    }


def main():
    with session_scope() as db:
        result = seed(db)
    print(f"Seeded {result['course_count']} courses, {result['module_count']} modules, "
          f"{result['lesson_count']} lessons.")


if __name__ == "__main__":
    main()
