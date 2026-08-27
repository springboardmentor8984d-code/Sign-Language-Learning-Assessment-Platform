"""
Rule data for the feedback engine.

This module intentionally only holds *data* (tables/dictionaries), not
logic, so new rules/letters can be added by extending these tables without
touching `feedback_engine.py` at all.

Finger states below ("extended" / "curled") are a simplified heuristic
approximation of standard ASL fingerspelling handshapes -- good enough to
produce directionally-useful corrective hints, not a biomechanically exact
model. Thresholds can be tuned in `feedback_engine.py` as real usage data
comes in.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

from app.services.course.asl_handshapes import ASL_HANDSHAPES

FingerState = str  # "extended" | "curled" | "any"

# Expected state of each finger, for ALL 26 letters -- sourced from the
# single canonical handshape table in services/course/asl_handshapes.py
# (also used by the reference-image generator) instead of duplicating this
# data. See that module's docstring for the "simplified heuristic, not
# biomechanically exact" disclaimer.
EXPECTED_FINGER_STATE: Dict[str, Dict[str, FingerState]] = {
    label: dict(spec.fingers) for label, spec in ASL_HANDSHAPES.items()
}

FINGER_DISPLAY_NAME = {
    "thumb": "thumb",
    "index": "index finger",
    "middle": "middle finger",
    "ring": "ring finger",
    "pinky": "pinky finger",
}

# Maps a finger to the `dist_0_to_<tip>` engineered feature that measures
# how far that fingertip is from the wrist (large = extended, small = curled).
FINGER_TIP_DISTANCE_FEATURE = {
    "thumb": "dist_0_to_4",
    "index": "dist_0_to_8",
    "middle": "dist_0_to_12",
    "ring": "dist_0_to_16",
    "pinky": "dist_0_to_20",
}

# Well-known look-alike letter pairs in ASL fingerspelling, with a targeted
# hint for when the model confuses one for the other.
CONFUSION_HINTS: Dict[Tuple[str, str], str] = {
    ("M", "N"): "M tucks the thumb under three fingers, N tucks it under two -- check your thumb placement.",
    ("N", "M"): "N tucks the thumb under two fingers, M under three -- check your thumb placement.",
    ("U", "V"): "U keeps the index and middle fingers together; V spreads them apart.",
    ("V", "U"): "V spreads the index and middle fingers apart; U keeps them together.",
    ("K", "V"): "K has the thumb touching between index and middle finger; V does not.",
    ("R", "U"): "R crosses the index and middle fingers; U keeps them straight and together.",
    ("A", "S"): "A keeps the thumb alongside the fist; S wraps the thumb across the front of the fingers.",
    ("S", "A"): "S wraps the thumb across the front of the fingers; A keeps it alongside the fist.",
    ("E", "S"): "Keep your fingertips curled down toward the palm for E, not wrapped into a full fist like S.",
    ("D", "F"): "D only extends the index finger; F touches thumb and index together with the rest extended.",
    ("O", "C"): "O closes the fingers and thumb into a tight circle; C leaves a visible gap like a claw shape.",
    ("I", "J"): "I holds the pinky up still; J traces the same handshape through a small hook motion.",
}

GENERIC_HINTS: List[str] = [
    "Hold your hand steady and centered in the camera frame.",
    "Make sure your palm orientation matches the reference image.",
    "Move a little closer so all fingers are clearly visible to the camera.",
]
