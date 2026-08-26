"""
lesson_service.py

Manages the learning content - the actual lesson data (what a sign
looks like, what it means, how hard it is). This has nothing to do
with AI/recognition - it's pure content management, which is why it
lives in its own `content/` folder rather than `services/` or `ai/`.
"""

from typing import Optional


# In-memory lesson data for now. Later this could move to a database
# or a JSON/YAML content file without changing the interface below.
_LESSONS = [
    {
        "id": 1,
        "sign": "A",
        "description": "Closed fist with thumb resting on the side of the index finger.",
        "meaning": "The letter A",
        "image": "assets/asl/A.jpg",
        "difficulty": "Beginner",
    },
    {
        "id": 2,
        "sign": "B",
        "description": "Flat hand with fingers together pointing up, thumb folded across the palm.",
        "meaning": "The letter B",
        "image": "assets/asl/B.jpg",
        "difficulty": "Beginner",
    },
    {
        "id": 3,
        "sign": "C",
        "description": "Hand curved into a C shape, as if holding a cup.",
        "meaning": "The letter C",
        "image": "assets/asl/C.jpg",
        "difficulty": "Beginner",
    },
    {
        "id": 4,
        "sign": "D",
        "description": "Index finger pointing up, other fingers curled touching the thumb to form a circle.",
        "meaning": "The letter D",
        "image": "assets/asl/D.jpg",
        "difficulty": "Beginner",
    },
    {
        "id": 5,
        "sign": "E",
        "description": "All fingers curled down with tips touching the thumb, forming a claw-like shape.",
        "meaning": "The letter E",
        "image": "assets/asl/E.jpg",
        "difficulty": "Beginner",
    },
    {
        "id": 6,
        "sign": "F",
        "description": "Index finger and thumb touch to form a circle; remaining fingers spread up.",
        "meaning": "The letter F",
        "image": "assets/asl/F.jpg",
        "difficulty": "Beginner",
    },
    {
        "id": 7,
        "sign": "G",
        "description": "Index finger points sideways, thumb points horizontally — like the start of a gun shape.",
        "meaning": "The letter G",
        "image": "assets/asl/G.jpg",
        "difficulty": "Beginner",
    },
    {
        "id": 8,
        "sign": "H",
        "description": "Index and middle fingers extended and held together, pointing sideways.",
        "meaning": "The letter H",
        "image": "assets/asl/H.jpg",
        "difficulty": "Beginner",
    },
    {
        "id": 9,
        "sign": "I",
        "description": "Fist with pinky finger extended upward.",
        "meaning": "The letter I",
        "image": "assets/asl/I.jpg",
        "difficulty": "Beginner",
    },
    {
        "id": 10,
        "sign": "J",
        "description": "Pinky extended, then trace a J shape in the air by moving the hand downward and curving.",
        "meaning": "The letter J",
        "image": "assets/asl/J.jpg",
        "difficulty": "Intermediate",
    },
    {
        "id": 11,
        "sign": "K",
        "description": "Index finger points up, middle finger angled out, thumb between them — like a peace sign with thumb.",
        "meaning": "The letter K",
        "image": "assets/asl/K.jpg",
        "difficulty": "Intermediate",
    },
    {
        "id": 12,
        "sign": "L",
        "description": "Index finger points up, thumb points out to the side — forming an L shape.",
        "meaning": "The letter L",
        "image": "assets/asl/L.jpg",
        "difficulty": "Beginner",
    },
    {
        "id": 13,
        "sign": "M",
        "description": "Three fingers (index, middle, ring) folded over the thumb; pinky tucked in.",
        "meaning": "The letter M",
        "image": "assets/asl/M.jpg",
        "difficulty": "Intermediate",
    },
    {
        "id": 14,
        "sign": "N",
        "description": "Two fingers (index and middle) folded over the thumb; others tucked in.",
        "meaning": "The letter N",
        "image": "assets/asl/N.jpg",
        "difficulty": "Intermediate",
    },
    {
        "id": 15,
        "sign": "O",
        "description": "All fingers curved down to meet the thumb, forming a rounded O shape.",
        "meaning": "The letter O",
        "image": "assets/asl/O.jpg",
        "difficulty": "Beginner",
    },
    {
        "id": 16,
        "sign": "P",
        "description": "Like K but with the hand tilted downward — index points down, middle finger out, thumb between.",
        "meaning": "The letter P",
        "image": "assets/asl/P.jpg",
        "difficulty": "Intermediate",
    },
    {
        "id": 17,
        "sign": "Q",
        "description": "Like G but hand points downward — index and thumb pinch downward.",
        "meaning": "The letter Q",
        "image": "assets/asl/Q.jpg",
        "difficulty": "Intermediate",
    },
    {
        "id": 18,
        "sign": "R",
        "description": "Index and middle fingers crossed over each other, pointing up.",
        "meaning": "The letter R",
        "image": "assets/asl/R.jpg",
        "difficulty": "Beginner",
    },
    {
        "id": 19,
        "sign": "S",
        "description": "Fist with thumb wrapped over the fingers.",
        "meaning": "The letter S",
        "image": "assets/asl/S.jpg",
        "difficulty": "Beginner",
    },
    {
        "id": 20,
        "sign": "T",
        "description": "Fist with thumb tucked between index and middle fingers.",
        "meaning": "The letter T",
        "image": "assets/asl/T.jpg",
        "difficulty": "Intermediate",
    },
    {
        "id": 21,
        "sign": "U",
        "description": "Index and middle fingers extended upward together, remaining fingers curled.",
        "meaning": "The letter U",
        "image": "assets/asl/U.jpg",
        "difficulty": "Beginner",
    },
    {
        "id": 22,
        "sign": "V",
        "description": "Index and middle fingers extended in a V shape (peace sign), others curled.",
        "meaning": "The letter V",
        "image": "assets/asl/V.jpg",
        "difficulty": "Beginner",
    },
    {
        "id": 23,
        "sign": "W",
        "description": "Index, middle, and ring fingers extended and spread apart; others curled.",
        "meaning": "The letter W",
        "image": "assets/asl/W.jpg",
        "difficulty": "Beginner",
    },
    {
        "id": 24,
        "sign": "X",
        "description": "Index finger bent into a hook shape, other fingers curled.",
        "meaning": "The letter X",
        "image": "assets/asl/X.jpg",
        "difficulty": "Intermediate",
    },
    {
        "id": 25,
        "sign": "Y",
        "description": "Thumb and pinky extended outward, other fingers curled — like a shaka/hang-loose sign.",
        "meaning": "The letter Y",
        "image": "assets/asl/Y.jpg",
        "difficulty": "Beginner",
    },
    {
        "id": 26,
        "sign": "Z",
        "description": "Index finger traces a Z shape in the air with a zigzag motion.",
        "meaning": "The letter Z",
        "image": "assets/asl/Z.jpg",
        "difficulty": "Intermediate",
    },
]


class LessonService:
    def get_all_lessons(self) -> list[dict]:
        """Lightweight summary version (id + sign) - for GET /lessons."""
        return [{"id": lesson["id"], "sign": lesson["sign"]} for lesson in _LESSONS]

    def get_lesson_by_id(self, lesson_id: int) -> Optional[dict]:
        """Full lesson details, or None - for GET /lessons/{id}."""
        for lesson in _LESSONS:
            if lesson["id"] == lesson_id:
                return lesson
        return None
from datetime import datetime

LESSONS = [
    {
        "id": 1,
        "sign": "A",
        "description": "Closed fist with thumb resting on the side.",
        "meaning": "Letter A in American Sign Language",
        "image": "assets/asl/A.jpg",
        "difficulty": "Beginner"
    },
    {
        "id": 2,
        "sign": "B",
        "description": "Four fingers held straight up, thumb tucked in.",
        "meaning": "Letter B in American Sign Language",
        "image": "assets/asl/B.jpg",
        "difficulty": "Beginner"
    },
    {
        "id": 3,
        "sign": "C",
        "description": "Hand curved into a C shape.",
        "meaning": "Letter C in American Sign Language",
        "image": "assets/asl/C.jpg",
        "difficulty": "Beginner"
    },
    {
        "id": 4,
        "sign": "D",
        "description": "Index finger pointing up, other fingers and thumb form a circle.",
        "meaning": "Letter D in American Sign Language",
        "image": "assets/asl/D.jpg",
        "difficulty": "Beginner"
    },
    {
        "id": 5,
        "sign": "E",
        "description": "Fingers bent down, thumb tucked under fingers.",
        "meaning": "Letter E in American Sign Language",
        "image": "assets/asl/E.jpg",
        "difficulty": "Beginner"
    }
]

class LessonService:
    def get_all_lessons(self):
        return {
            "success": True,
            "message": "Lessons fetched successfully.",
            "data": [{"id": l["id"], "sign": l["sign"]} for l in LESSONS],
            "timestamp": datetime.now().isoformat()
        }

    def get_lesson_by_id(self, lesson_id: int):
        lesson = next((l for l in LESSONS if l["id"] == lesson_id), None)
        if not lesson:
            return {
                "success": False,
                "message": f"Lesson {lesson_id} not found.",
                "data": None,
                "timestamp": datetime.now().isoformat()
            }
        return {
            "success": True,
            "message": "Lesson fetched successfully.",
            "data": lesson,
            "timestamp": datetime.now().isoformat()
        }
