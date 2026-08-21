"""
feedback_rules.py
--------------------
Sprint 5 / Phase 10-13: turns Deviations (deviation_analysis.py) into
learner-facing feedback, ranked and limited so the learner isn't
overwhelmed, plus the explainable component scores that make up
gesture_quality_score.

Categories (Phase 10) are a plain string enum-like set - kept as
strings (not a Python Enum) so they serialize directly into the
JSONB `detected_issues`/`feedback` columns without a custom encoder.
"""

from app.ai.assessment.deviation_analysis import Deviation

CATEGORIES = {
    "HAND_POSITION", "HAND_ORIENTATION", "THUMB_POSITION", "INDEX_FINGER",
    "MIDDLE_FINGER", "RING_FINGER", "LITTLE_FINGER", "FINGER_SPACING",
    "GESTURE_STABILITY", "CAMERA_POSITION", "CONFIDENCE", "GENERAL",
}

_FINGER_TO_CATEGORY = {
    "thumb": "THUMB_POSITION", "index": "INDEX_FINGER", "middle": "MIDDLE_FINGER",
    "ring": "RING_FINGER", "pinky": "LITTLE_FINGER",
}
_FINGER_LABEL = {
    "thumb": "thumb", "index": "index finger", "middle": "middle finger",
    "ring": "ring finger", "pinky": "little finger",
}

# Phase 11: don't overwhelm the learner - one primary + at most this many secondary items.
_MAX_SECONDARY_FEEDBACK = 2


def deviation_to_feedback(d: Deviation) -> tuple[str, str]:
    """Returns (category, message) for one deviation - a specific,
    evidence-based correction, never a vague 'wrong gesture'."""
    label = _FINGER_LABEL.get(d.finger, d.finger or "hand")
    category = _FINGER_TO_CATEGORY.get(d.finger, "HAND_POSITION")

    if d.feature.endswith("_mcp_angle") or d.feature.endswith("_dip_angle"):
        joint = "outer joint of your " if d.feature.endswith("_dip_angle") else ""
        if d.direction == "below_range":  # angle smaller than typical -> too curled/bent
            return category, f"Try straightening the {joint}{label} a bit more."
        else:  # angle larger than typical -> too straight/extended
            return category, f"Try curling the {joint}{label} in a bit more."

    if d.feature == "thumb_to_palm_distance":
        if d.direction == "above_range":
            return "THUMB_POSITION", "Bring your thumb a little closer to your palm."
        return "THUMB_POSITION", "Move your thumb slightly away from your palm."

    if d.feature.startswith("dist_") or d.feature == "finger_spread":
        readable = d.feature.replace("dist_", "").replace("_", " and ")
        if d.direction == "below_range":
            return "FINGER_SPACING", f"Spread your {readable} fingers a little further apart."
        return "FINGER_SPACING", f"Keep your {readable} fingers a little closer together."

    return "GENERAL", f"Adjust your {label} slightly to better match the expected shape."


def build_feedback(deviations: list[Deviation]) -> dict:
    """
    Phase 11 (priority): ranks by severity, deduplicates so at most one
    message per finger/category (the highest-severity one), and caps
    the total at 1 primary + up to 2 secondary.
    """
    seen_categories: set[str] = set()
    ranked: list[tuple[str, str]] = []
    for d in deviations:  # already sorted by severity, descending
        category, message = deviation_to_feedback(d)
        if category in seen_categories:
            continue
        seen_categories.add(category)
        ranked.append((category, message))

    if not ranked:
        return {"primary": None, "secondary": []}

    primary_category, primary_message = ranked[0]
    secondary = [m for _, m in ranked[1:1 + _MAX_SECONDARY_FEEDBACK]]
    return {"primary": primary_message, "primary_category": primary_category, "secondary": secondary}


# ---------------------------------------------------------------- #
# Phase 13: explainable component scores, 0-100 throughout (chosen
# convention - see assessment_engine.py for where these combine into
# gesture_quality_score).
# ---------------------------------------------------------------- #

def finger_configuration_score(deviations: list[Deviation]) -> float:
    """How well the finger joint angles matched the reference, 0-100.
    100 = no angle deviations detected at all."""
    angle_devs = [d for d in deviations if d.feature.endswith(("_mcp_angle", "_dip_angle"))]
    if not angle_devs:
        return 100.0
    penalty = sum(d.severity for d in angle_devs) / len(angle_devs)
    return round(max(0.0, 100.0 * (1 - penalty)), 2)


def shape_score(deviations: list[Deviation]) -> float:
    """How well fingertip distances/spread matched the reference, 0-100."""
    shape_devs = [d for d in deviations if d.feature.startswith("dist_") or d.feature == "finger_spread"
                  or d.feature == "thumb_to_palm_distance"]
    if not shape_devs:
        return 100.0
    penalty = sum(d.severity for d in shape_devs) / len(shape_devs)
    return round(max(0.0, 100.0 * (1 - penalty)), 2)


def orientation_score(orientation: dict) -> float:
    """
    Phase 6/13: conservative by design - today this only confirms the
    orientation geometry was computable at all (valid landmarks), NOT a
    fine-grained "correct rotation" score. There is no reliable
    per-sign reference for hand rotation in this dataset (2D landmarks
    don't support that - see hand_orientation()'s docstring), so
    claiming a graded orientation-accuracy score would be fabricating
    precision the data can't support. 100 = geometry valid, 0 = it
    wasn't computable (e.g. malformed landmarks).
    """
    if not orientation or orientation.get("wrist_to_middle_angle_deg") is None:
        return 0.0
    return 100.0
