"""
Canonical ASL fingerspelling handshape data, for all 26 letters.

This is the SINGLE SOURCE OF TRUTH consumed by both:
  1. The Feedback Engine (services/feedback/rules.py imports
     `EXPECTED_FINGER_STATE` from here instead of duplicating it), and
  2. The reference-image generator (services/course/reference_image_service.py),
     which renders a clean, consistent, license-free SVG diagram straight
     from this data instead of using scraped/dataset photos.

Every entry is a simplified, direction-agnostic approximation of the real
handshape (documented per-letter where the simplification loses an
important nuance, e.g. M vs N vs T all collapse to "all curled" here --
they differ by *where* the thumb is tucked, not by which fingers are
extended, so the finger-state model alone can't distinguish them; the
`shape_note` field carries that nuance in text instead of fabricating a
finger-state difference that doesn't exist in this simplified model).

This is intentionally NOT a biomechanically exact model -- see the
existing disclaimer that used to live in rules.py, preserved below.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Literal

FingerState = str  # "extended" | "curled"
Orientation = Literal["up", "side", "down"]


@dataclass(frozen=True)
class HandshapeSpec:
    fingers: Dict[str, FingerState]
    orientation: Orientation = "up"
    shape_note: str = ""
    has_motion: bool = False  # J, Z -- traced rather than held static


# Simplified heuristic approximation of standard ASL fingerspelling
# handshapes -- good enough for corrective hints and a schematic reference
# diagram, not a biomechanically exact model. Thresholds/labels can be
# tuned as real usage data comes in.
ASL_HANDSHAPES: Dict[str, HandshapeSpec] = {
    "A": HandshapeSpec(
        {"thumb": "extended", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "curled"}
    ),
    "B": HandshapeSpec(
        {"thumb": "curled", "index": "extended", "middle": "extended", "ring": "extended", "pinky": "extended"}
    ),
    "C": HandshapeSpec(
        {"thumb": "curled", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "curled"},
        shape_note="Fingers and thumb curve together into an open 'C' shape (not a closed fist).",
    ),
    "D": HandshapeSpec(
        {"thumb": "curled", "index": "extended", "middle": "curled", "ring": "curled", "pinky": "curled"}
    ),
    "E": HandshapeSpec(
        {"thumb": "curled", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "curled"},
        shape_note="Fingertips curl down to touch the thumb.",
    ),
    "F": HandshapeSpec(
        {"thumb": "curled", "index": "curled", "middle": "extended", "ring": "extended", "pinky": "extended"},
        shape_note="Thumb and index fingertip touch; other three fingers stay extended.",
    ),
    "G": HandshapeSpec(
        {"thumb": "extended", "index": "extended", "middle": "curled", "ring": "curled", "pinky": "curled"},
        orientation="side",
    ),
    "H": HandshapeSpec(
        {"thumb": "curled", "index": "extended", "middle": "extended", "ring": "curled", "pinky": "curled"},
        orientation="side",
    ),
    "I": HandshapeSpec(
        {"thumb": "curled", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "extended"}
    ),
    "J": HandshapeSpec(
        {"thumb": "curled", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "extended"},
        has_motion=True,
        shape_note="Same handshape as I, traced through a small hook/J motion in the air.",
    ),
    "K": HandshapeSpec(
        {"thumb": "extended", "index": "extended", "middle": "extended", "ring": "curled", "pinky": "curled"},
        shape_note="Thumb touches between the base of the index and middle fingers.",
    ),
    "L": HandshapeSpec(
        {"thumb": "extended", "index": "extended", "middle": "curled", "ring": "curled", "pinky": "curled"}
    ),
    "M": HandshapeSpec(
        {"thumb": "curled", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "curled"},
        shape_note="Thumb tucks under the first THREE fingers (index, middle, ring).",
    ),
    "N": HandshapeSpec(
        {"thumb": "curled", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "curled"},
        shape_note="Thumb tucks under the first TWO fingers (index, middle) only.",
    ),
    "O": HandshapeSpec(
        {"thumb": "curled", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "curled"},
        shape_note="Fingertips and thumb touch, forming a closed circle.",
    ),
    "P": HandshapeSpec(
        {"thumb": "extended", "index": "extended", "middle": "extended", "ring": "curled", "pinky": "curled"},
        orientation="down",
        shape_note="Same handshape as K, pointed downward.",
    ),
    "Q": HandshapeSpec(
        {"thumb": "extended", "index": "extended", "middle": "curled", "ring": "curled", "pinky": "curled"},
        orientation="down",
        shape_note="Same handshape as G, pointed downward.",
    ),
    "R": HandshapeSpec(
        {"thumb": "curled", "index": "extended", "middle": "extended", "ring": "curled", "pinky": "curled"},
        shape_note="Index and middle fingers cross.",
    ),
    "S": HandshapeSpec(
        {"thumb": "curled", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "curled"},
        shape_note="Closed fist; thumb wraps across the FRONT of the fingers.",
    ),
    "T": HandshapeSpec(
        {"thumb": "curled", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "curled"},
        shape_note="Closed fist; thumb tucks between the index and middle fingers.",
    ),
    "U": HandshapeSpec(
        {"thumb": "curled", "index": "extended", "middle": "extended", "ring": "curled", "pinky": "curled"},
        shape_note="Index and middle fingers extended together, touching.",
    ),
    "V": HandshapeSpec(
        {"thumb": "curled", "index": "extended", "middle": "extended", "ring": "curled", "pinky": "curled"},
        shape_note="Index and middle fingers extended, spread apart.",
    ),
    "W": HandshapeSpec(
        {"thumb": "curled", "index": "extended", "middle": "extended", "ring": "extended", "pinky": "curled"}
    ),
    "X": HandshapeSpec(
        {"thumb": "curled", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "curled"},
        shape_note="Fist with the index finger hooked (bent at the middle knuckle).",
    ),
    "Y": HandshapeSpec(
        {"thumb": "extended", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "extended"}
    ),
    "Z": HandshapeSpec(
        {"thumb": "curled", "index": "extended", "middle": "curled", "ring": "curled", "pinky": "curled"},
        has_motion=True,
        shape_note="Same handshape as D, traced through a Z motion in the air.",
    ),
}

LETTER_DESCRIPTIONS: Dict[str, str] = {
    "A": "Make a fist with your thumb resting alongside your index finger.",
    "B": "Hold your hand flat, fingers together and pointing up, thumb tucked across the palm.",
    "C": "Curve your fingers and thumb into a 'C' shape.",
    "D": "Point your index finger up, other fingers curled with thumb touching them.",
    "E": "Curl all fingers down so the tips touch the thumb.",
    "F": "Touch thumb and index fingertip together, other three fingers extended.",
    "G": "Point index finger and thumb sideways, like a small gun shape.",
    "H": "Extend index and middle fingers together, pointing sideways.",
    "I": "Make a fist and extend only your pinky finger upward.",
    "J": "Extend your pinky and trace the shape of a J in the air.",
    "K": "Extend index and middle finger in a V, thumb touching between them.",
    "L": "Extend thumb and index finger to form an L shape.",
    "M": "Tuck your thumb under your first three fingers.",
    "N": "Tuck your thumb under your first two fingers.",
    "O": "Curve all fingers and thumb together to form an 'O'.",
    "P": "Like K, but pointed downward.",
    "Q": "Like G, but pointed downward.",
    "R": "Cross your index and middle fingers.",
    "S": "Make a fist with your thumb wrapped across the front of your fingers.",
    "T": "Make a fist with your thumb tucked between your index and middle finger.",
    "U": "Extend index and middle finger together, pointing up.",
    "V": "Extend index and middle finger apart in a V shape.",
    "W": "Extend index, middle, and ring finger apart.",
    "X": "Make a fist and hook your index finger.",
    "Y": "Extend your thumb and pinky finger, curl the rest.",
    "Z": "Extend your index finger and trace the shape of a Z in the air.",
    "space": "Hold your hand flat, palm facing forward, to sign a space between words.",
    "del": "Signal a deletion with a quick side-to-side wave of an open hand.",
    "nothing": "Relax your hand naturally -- no specific handshape is being signed.",
}


def get_handshape(label: str) -> HandshapeSpec | None:
    return ASL_HANDSHAPES.get(label.upper())


def get_description(label: str) -> str:
    return LETTER_DESCRIPTIONS.get(label.upper(), LETTER_DESCRIPTIONS.get(label, "Practice this handshape carefully."))
