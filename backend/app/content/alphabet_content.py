"""
alphabet_content.py
----------------------
Sprint 2 / Phase 4-5: raw content data for the "ASL Alphabet
Fundamentals" beginner course - all 26 letters, A-Z.

Organization chosen (Phase 4): one module per 6-7 letters, in
alphabetical order, since that's the most predictable/learnable
grouping for a first alphabet course (matches how most ASL
fingerspelling primers group letters) - no other grouping (by hand
shape similarity, by difficulty, etc.) was obviously better for a
*first* course, so the simplest one was chosen and documented rather
than over-engineered:

  Module 1: A-F
  Module 2: G-L
  Module 3: M-R
  Module 4: S-Z

Lesson ids are 1-26 in alphabetical order (A=1, ..., Z=26) - this is
deliberate, not incidental: SessionResponse.lesson_id, AttemptRecord.lesson_id,
and assessment_service's "next lesson" logic are typed as plain `int`
throughout the existing Sprint 1 codebase, and preserving a simple
sequential mapping means none of that had to change this sprint.

`recognition_mode` here reflects an ASL fact, not a guess: J and Z are
the two fingerspelled letters that require tracing a motion path
through the air rather than holding a static hand-shape, so no
per-frame/static classifier - this one included - can structurally
recognize them. Every other letter is a held, static hand-shape.
`recognition_available` is deliberately NOT set here - it's computed
by recognition_support.py from the actual trained model's real
classes_, at content build time (see course_service.py).

Descriptions and instructions below are general, widely-documented ASL
fingerspelling hand-shapes - concise and educational, not exhaustive
anatomical instruction. `expected_fingers` is the SAME kind of
approximate, heuristic reference the original A-E content used (binary
extended/curled per finger) - it feeds only the supplementary feedback
text (feedback_engine.py), never the AI model's own prediction, and
letters whose real shape isn't well captured by a 5-finger
extended/curled binary (crossed fingers, touching fingertips, etc.)
are noted as approximate in the per-letter `notes` field.

No reference image/video assets exist in this repo yet (frontend/src/assets
is empty) - every lesson's media is left media_available=False rather
than pointing at a path that doesn't exist (Phase 5's explicit instruction).
"""

MODULES = [
    {"id": "asl-alpha-m1", "title": "Module 1: A-F", "description": "The first six letters of the ASL manual alphabet.", "order": 1, "letters": "ABCDEF"},
    {"id": "asl-alpha-m2", "title": "Module 2: G-L", "description": "Letters G through L.", "order": 2, "letters": "GHIJKL"},
    {"id": "asl-alpha-m3", "title": "Module 3: M-R", "description": "Letters M through R.", "order": 3, "letters": "MNOPQR"},
    {"id": "asl-alpha-m4", "title": "Module 4: S-Z", "description": "Letters S through Z, including the two motion-based letters J and Z.", "order": 4, "letters": "STUVWXYZ"},
]

# One entry per letter. `mode` defaults to "static" and is only overridden for J/Z below.
_LETTERS = {
    "A": {"description": "Closed fist with the thumb resting alongside the index finger.",
          "instructions": ["Make a fist.", "Rest your thumb against the side of your index finger, not across the front."],
          "fingers": {"thumb": "extended", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "curled"}},
    "B": {"description": "Flat hand, fingers together and pointing up, thumb folded across the palm.",
          "instructions": ["Hold your hand flat with fingers together, pointing up.", "Fold your thumb in across your palm."],
          "fingers": {"thumb": "curled", "index": "extended", "middle": "extended", "ring": "extended", "pinky": "extended"}},
    "C": {"description": "Hand curved into a 'C' shape, mimicking the letter's outline.",
          "instructions": ["Curve your fingers and thumb together.", "Leave a gap between thumb and fingers, like you're holding a small cup."],
          "fingers": {"thumb": "curled", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "curled"},
          "notes": "The curled/extended binary doesn't capture the curved 'C' shape well - fingers are curved, not fully closed."},
    "D": {"description": "Index finger pointing up, other fingers curled to touch the thumb.",
          "instructions": ["Point your index finger straight up.", "Curl your middle, ring, and pinky fingers to touch your thumb."],
          "fingers": {"thumb": "curled", "index": "extended", "middle": "curled", "ring": "curled", "pinky": "curled"}},
    "E": {"description": "Fingers curled down to touch the thumb, forming a claw-like shape.",
          "instructions": ["Curl all four fingers down.", "Bring your thumb in to touch their tips."],
          "fingers": {"thumb": "curled", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "curled"}},
    "F": {"description": "Thumb and index finger touch to form a circle, other three fingers extended up.",
          "instructions": ["Touch the tip of your thumb to the tip of your index finger.", "Keep your middle, ring, and pinky fingers extended and spread."],
          "fingers": {"thumb": "curled", "index": "curled", "middle": "extended", "ring": "extended", "pinky": "extended"},
          "notes": "Thumb and index are curled toward each other to touch, not fully closed."},
    "G": {"description": "Index finger and thumb extended and pointing sideways, other fingers curled.",
          "instructions": ["Point your index finger and thumb out to the side, parallel to each other.", "Curl your other three fingers into your palm."],
          "fingers": {"thumb": "extended", "index": "extended", "middle": "curled", "ring": "curled", "pinky": "curled"}},
    "H": {"description": "Index and middle fingers extended together, pointing sideways, thumb alongside.",
          "instructions": ["Extend your index and middle fingers together, pointing sideways.", "Curl your ring and pinky fingers in."],
          "fingers": {"thumb": "curled", "index": "extended", "middle": "extended", "ring": "curled", "pinky": "curled"}},
    "I": {"description": "Pinky finger extended up, other fingers curled into a fist, thumb across.",
          "instructions": ["Make a fist.", "Extend only your pinky finger straight up."],
          "fingers": {"thumb": "curled", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "extended"}},
    "J": {"description": "Start in the 'I' hand-shape, then trace the path of the letter J through the air with your pinky.",
          "instructions": ["Form the 'I' hand-shape (pinky extended, other fingers curled).", "Trace a 'J' in the air with your pinky, starting down, curving, then up."],
          "fingers": {}, "mode": "dynamic"},
    "K": {"description": "Index and middle fingers extended up in a V, thumb touching between them.",
          "instructions": ["Extend your index and middle fingers up in a V shape.", "Touch your thumb to the middle knuckle of your middle finger."],
          "fingers": {"thumb": "extended", "index": "extended", "middle": "extended", "ring": "curled", "pinky": "curled"}},
    "L": {"description": "Index finger up, thumb out to the side, forming an L shape.",
          "instructions": ["Point your index finger straight up.", "Extend your thumb out to the side, forming a right angle."],
          "fingers": {"thumb": "extended", "index": "extended", "middle": "curled", "ring": "curled", "pinky": "curled"}},
    "M": {"description": "Thumb tucked under the index, middle, and ring fingers.",
          "instructions": ["Fold your index, middle, and ring fingers down over your thumb.", "Keep your pinky curled in as well."],
          "fingers": {"thumb": "curled", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "curled"},
          "notes": "Distinguished from N by how many fingers cover the thumb - not fully captured by this heuristic."},
    "N": {"description": "Thumb tucked under the index and middle fingers.",
          "instructions": ["Fold your index and middle fingers down over your thumb.", "Keep your ring and pinky fingers curled."],
          "fingers": {"thumb": "curled", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "curled"},
          "notes": "Distinguished from M by how many fingers cover the thumb - not fully captured by this heuristic."},
    "O": {"description": "Fingers and thumb curved together to form an 'O' shape.",
          "instructions": ["Curve all fingers and your thumb to touch, forming a circle."],
          "fingers": {"thumb": "curled", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "curled"}},
    "P": {"description": "Like K, but pointing downward.",
          "instructions": ["Form the 'K' hand-shape (index and middle extended, thumb between them).", "Point the whole hand-shape downward."],
          "fingers": {"thumb": "extended", "index": "extended", "middle": "extended", "ring": "curled", "pinky": "curled"}},
    "Q": {"description": "Like G, but pointing downward.",
          "instructions": ["Form the 'G' hand-shape (index and thumb extended, parallel).", "Point the whole hand-shape downward."],
          "fingers": {"thumb": "extended", "index": "extended", "middle": "curled", "ring": "curled", "pinky": "curled"}},
    "R": {"description": "Index and middle fingers crossed, other fingers curled.",
          "instructions": ["Extend your index and middle fingers.", "Cross your middle finger over your index finger."],
          "fingers": {"thumb": "curled", "index": "extended", "middle": "extended", "ring": "curled", "pinky": "curled"},
          "notes": "Crossed fingers aren't captured by this extended/curled heuristic."},
    "S": {"description": "Closed fist with the thumb wrapped across the front of the fingers.",
          "instructions": ["Make a fist.", "Wrap your thumb across the front of your curled fingers, not to the side."],
          "fingers": {"thumb": "curled", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "curled"},
          "notes": "Distinguished from A by thumb position (across the front vs. along the side) - not captured by this heuristic."},
    "T": {"description": "Thumb tucked between the index and middle fingers, fist closed.",
          "instructions": ["Make a loose fist.", "Tuck your thumb between your index and middle fingers."],
          "fingers": {"thumb": "extended", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "curled"}},
    "U": {"description": "Index and middle fingers extended up together, close, other fingers curled.",
          "instructions": ["Extend your index and middle fingers straight up, held close together.", "Curl your ring and pinky fingers in."],
          "fingers": {"thumb": "curled", "index": "extended", "middle": "extended", "ring": "curled", "pinky": "curled"}},
    "V": {"description": "Index and middle fingers extended in a V shape (like a peace sign).",
          "instructions": ["Extend your index and middle fingers up, spread apart in a V.", "Curl your ring and pinky fingers in."],
          "fingers": {"thumb": "curled", "index": "extended", "middle": "extended", "ring": "curled", "pinky": "curled"},
          "notes": "Distinguished from U by the spread between index and middle fingers - not captured by this heuristic."},
    "W": {"description": "Index, middle, and ring fingers extended and spread apart, thumb holds the pinky down.",
          "instructions": ["Extend your index, middle, and ring fingers, spread apart.", "Use your thumb to hold your pinky down."],
          "fingers": {"thumb": "curled", "index": "extended", "middle": "extended", "ring": "extended", "pinky": "curled"}},
    "X": {"description": "Index finger curled into a hook shape, other fingers curled, thumb alongside.",
          "instructions": ["Make a loose fist.", "Curl your index finger into a hook, keeping it partly raised."],
          "fingers": {"thumb": "curled", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "curled"},
          "notes": "The hooked index finger isn't fully captured by this extended/curled heuristic."},
    "Y": {"description": "Thumb and pinky extended out, other three fingers curled (like a 'hang loose' shape).",
          "instructions": ["Extend your thumb and pinky finger out to the sides.", "Curl your index, middle, and ring fingers into your palm."],
          "fingers": {"thumb": "extended", "index": "curled", "middle": "curled", "ring": "curled", "pinky": "extended"}},
    "Z": {"description": "Trace the path of the letter Z through the air with your index finger.",
          "instructions": ["Extend your index finger, other fingers curled.", "Trace a 'Z' shape in the air: across, diagonally down, then across again."],
          "fingers": {}, "mode": "dynamic"},
}


def _module_for_letter(letter: str) -> str:
    for module in MODULES:
        if letter in module["letters"]:
            return module["id"]
    raise ValueError(f"Letter {letter!r} is not assigned to any module - check MODULES.")


def iter_letter_entries():
    """Yields (order, letter, module_id, entry_dict) for all 26 letters, in alphabetical order."""
    for i, letter in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ", start=1):
        entry = _LETTERS[letter]
        yield i, letter, _module_for_letter(letter), entry
