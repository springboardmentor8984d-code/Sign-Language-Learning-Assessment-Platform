"""
Wires your scripts/feedback_engine.py (real logic, but never imported by
anything before this) into the live assessment flow.

FeedbackEngine has specific biomechanical rules for letters A, B, and V
(e.g. "your thumb isn't extended", "curl your ring and pinky down"). For any
other letter, it has no letter-specific data, and its own generic fallback
message would just duplicate the "AI detected X, expected Y" line the
assessment router already appends — so we only surface engine output when
it actually adds information over that generic line.
"""
from typing import List, Optional

from scripts.feedback_engine import FeedbackEngine

_engine = FeedbackEngine()

_GENERIC_FALLBACK_MARKER = "Carefully review the standard hand shape for"


def generate_structural_feedback(
    expected: str, predicted: Optional[str], raw_hand_landmarks
) -> List[str]:
    """Returns a specific hand-shape correction tip when one exists, otherwise []."""
    if not predicted or expected == predicted:
        return []
    if expected not in _engine.rules or raw_hand_landmarks is None:
        return []

    message = _engine.generate_feedback(expected, predicted, raw_hand_landmarks)
    if not message or _GENERIC_FALLBACK_MARKER in message:
        return []  # nothing letter-specific to add
    return [message]


def supported_letters() -> List[str]:
    """Letters FeedbackEngine has real structural rules for."""
    return sorted(_engine.rules.keys())
