"""
backend/app/courses.py

Defines what's actually IN each course, loaded from the real metadata
files generated earlier in the pipeline (not hardcoded lists that could
drift out of sync with what the model/UI actually support).
"""

import json
from pathlib import Path
from typing import List

PROJECT_ROOT = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform2")
SIGNS_METADATA_PATH = PROJECT_ROOT / "metadata" / "signs.json"
DEPLOYABLE_WLASL_PATH = PROJECT_ROOT / "processed" / "wlasl" / "deployable_classes.json"


def get_asl_alphabet_items() -> List[str]:
    """The 26 real alphabet letters (excludes del/nothing/space control classes)."""
    if not SIGNS_METADATA_PATH.exists():
        return []
    with open(SIGNS_METADATA_PATH, "r", encoding="utf-8") as f:
        signs = json.load(f)
    return sorted([name for name, info in signs.items() if info.get("type") == "alphabet"])


def get_wlasl_words_items() -> List[str]:
    """The 14 real WLASL words that tested SOLID (recall >= 0.5)."""
    if not DEPLOYABLE_WLASL_PATH.exists():
        return []
    with open(DEPLOYABLE_WLASL_PATH, "r", encoding="utf-8") as f:
        return sorted(json.load(f)["deployable_classes"])


COURSES = {
    "asl_alphabet": {
        "name": "ASL Alphabet",
        "get_items": get_asl_alphabet_items,
    },
    "wlasl_words": {
        "name": "WLASL Words",
        "get_items": get_wlasl_words_items,
    },
}


def get_course_items(course_key: str) -> List[str]:
    course = COURSES.get(course_key)
    if not course:
        return []
    return course["get_items"]()
