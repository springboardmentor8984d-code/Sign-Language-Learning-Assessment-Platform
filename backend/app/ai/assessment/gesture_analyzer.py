"""
gesture_analyzer.py
----------------------
Sprint 5 / Phase 3, 5, 6: turns raw landmark geometry
(landmark_geometry.py) into the interpretable features the rest of
the assessment engine reasons about.

Three things live here, all pure functions over normalized landmarks:

  1. compute_geometric_features() - the full flat feature vector used
     both to build reference profiles (scripts/build_reference_profiles.py)
     and to score a live attempt (deviation_analysis.py). The SAME
     function is used for both, so a live attempt is always compared
     on an apples-to-apples basis with what the profiles were built from.

  2. get_finger_states() - Phase 5's 3-state model (extended /
     partially_bent / bent), from real joint angles - not the old
     tip-vs-wrist-distance binary heuristic (see finger_state.py,
     kept as a backward-compatible adapter over this).

  3. hand_orientation() - Phase 6's conservative orientation estimate.
     Deliberately limited to what 2D landmark geometry can actually
     support - see its docstring.
"""

import math

from app.ai.assessment import landmark_geometry as geo

# Phase 27: DEFAULT thresholds are an explicit, labeled HEURISTIC
# fallback - used only when no data-derived thresholds are available
# (e.g. a unit test calling get_finger_states() directly, or
# reference_profiles.py failing to load). The real, data-derived
# thresholds computed from the training set's actual angle
# distributions are stored in the reference profile file and passed
# in by assessment_engine.py during normal operation - see
# scripts/build_reference_profiles.py's `state_thresholds` output and
# docs/sign_accuracy_assessment.md section 9 ("Thresholds").
DEFAULT_STATE_THRESHOLDS = {
    "bent_max": 90.0,       # mcp_angle below this -> "bent"
    "partial_max": 150.0,   # mcp_angle below this (and above bent_max) -> "partially_bent"; above -> "extended"
}


def compute_geometric_features(landmarks: list[float]) -> dict[str, float] | None:
    """
    Returns a flat dict of interpretable geometric features, or None
    if the landmarks are malformed (Phase 4: never crash on bad input).
    Every feature is either an angle in degrees or a normalized
    distance (landmarks are already scale-normalized by
    normalize_row() before reaching here - see that function's
    docstring for why raw pixel distances are never used).
    """
    points = geo.points_from_flat(landmarks)
    if points is None:
        return None

    features: dict[str, float] = {}

    for finger in ("index", "middle", "ring", "pinky"):
        angles = geo.finger_flexion_angles(points, finger)
        features[f"{finger}_mcp_angle"] = angles["mcp_angle"]
        features[f"{finger}_dip_angle"] = angles["dip_angle"]

    thumb_angles = geo.thumb_flexion_angles(points)
    features["thumb_mcp_angle"] = thumb_angles["mcp_angle"]
    features["thumb_dip_angle"] = thumb_angles["dip_angle"]

    features["dist_thumb_index"] = geo.fingertip_distance(points, "thumb", "index")
    features["dist_index_middle"] = geo.fingertip_distance(points, "index", "middle")
    features["dist_middle_ring"] = geo.fingertip_distance(points, "middle", "ring")
    features["dist_ring_pinky"] = geo.fingertip_distance(points, "ring", "pinky")

    # "How far the thumb tip sits from the palm" - the middle MCP is a
    # stable palm-center reference point already used elsewhere in this
    # module (geo.hand_span).
    features["thumb_to_palm_distance"] = geo.distance(points[geo.THUMB_TIP], points[geo.MIDDLE_MCP])

    # Finger spread: average of the three adjacent-fingertip gaps,
    # excluding the thumb (whose spread behaves very differently - it's
    # opposable, not just abducted like the other four).
    features["finger_spread"] = round(
        (features["dist_index_middle"] + features["dist_middle_ring"] + features["dist_ring_pinky"]) / 3, 5
    )

    return features


def get_finger_states(landmarks: list[float], thresholds: dict | None = None) -> dict[str, dict]:
    """
    Phase 5: returns, per finger, a structured state - NOT the old
    binary tip-distance-from-wrist heuristic. Uses the MCP-joint
    flexion angle (the primary curl indicator) against `thresholds`
    (falls back to DEFAULT_STATE_THRESHOLDS - see its docstring for
    why that fallback is explicitly labeled a heuristic, not a
    calibrated value).

    Returns:
        {"index": {"state": "extended"|"partially_bent"|"bent",
                    "mcp_angle": float, "dip_angle": float}, ...}
    """
    thresholds = thresholds or DEFAULT_STATE_THRESHOLDS
    points = geo.points_from_flat(landmarks)
    if points is None:
        return {}

    states = {}
    for finger in ("index", "middle", "ring", "pinky"):
        angles = geo.finger_flexion_angles(points, finger)
        states[finger] = {**angles, "state": _classify_angle(angles["mcp_angle"], thresholds)}

    thumb_angles = geo.thumb_flexion_angles(points)
    # Thumb's natural range of motion is smaller/differently-shaped than
    # the other fingers (Phase 5's explicit "thumb needs separate logic") -
    # it reuses the same 3-bucket classifier but is never assumed to share
    # the exact same degree boundaries in the profile/threshold data.
    states["thumb"] = {**thumb_angles, "state": _classify_angle(thumb_angles["mcp_angle"], thresholds)}

    return states


def _classify_angle(angle: float, thresholds: dict) -> str:
    if angle < thresholds["bent_max"]:
        return "bent"
    if angle < thresholds["partial_max"]:
        return "partially_bent"
    return "extended"


def hand_orientation(landmarks: list[float]) -> dict:
    """
    Phase 6: a CONSERVATIVE orientation estimate. MediaPipe's 2D/weak-3D
    hand landmarks do not give reliable true 3D palm-normal orientation
    (no real depth sensor) - so this deliberately only reports what 2D
    geometry can actually support:

      - "wrist_to_middle_angle_deg": the angle (0-360) of the vector
        from wrist to middle-finger MCP, in image-plane degrees. This
        approximates "which way the hand is pointing" in the 2D frame
        (e.g. ~90 degrees pointing straight up), and is genuinely
        measurable from these landmarks.
      - "mcp_row_spread": how spread out the 4 non-thumb MCP knuckles
        are relative to hand_span - a rough proxy for whether the palm
        is facing the camera (wide spread) or turned to the side
        (narrow spread), NOT a precise rotation angle.

    Explicitly NOT claimed: palm-normal direction, true 3D rotation,
    or front/back-of-hand discrimination - none of those are reliably
    recoverable from this landmark set, and this function does not
    pretend otherwise (see docs/assessment_limitations.md).
    """
    points = geo.points_from_flat(landmarks)
    if points is None:
        return {"wrist_to_middle_angle_deg": None, "mcp_row_spread": None}

    wrist, middle_mcp = points[geo.WRIST], points[geo.MIDDLE_MCP]
    dx, dy = middle_mcp[0] - wrist[0], middle_mcp[1] - wrist[1]
    angle = math.degrees(math.atan2(-dy, dx)) % 360  # -dy: image y grows downward, flip for an intuitive "up=90"

    span = geo.hand_span(points) or 1e-6
    row_width = geo.distance(points[geo.INDEX_MCP], points[geo.PINKY_MCP])
    spread = round(row_width / span, 4)

    return {"wrist_to_middle_angle_deg": round(angle, 2), "mcp_row_spread": spread}
