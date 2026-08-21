"""
landmark_geometry.py
-----------------------
Sprint 5 / Phase 2-4: pure, reusable geometric primitives over
MediaPipe's 21 hand landmarks. This module does NOT run MediaPipe and
does NOT normalize landmarks - it receives whatever
`app.ai.ml.preprocessing.normalization.normalize_row()` already
produced (the same normalized features the classifier itself uses -
see predictor.py, which passes `features` through as
`PredictionResult.landmarks`). Reusing that exact representation means
this module can never silently drift from what the model was trained
on.

Every function here is defensive by design (Phase 4): malformed,
missing, or degenerate landmarks (duplicate points, zero-length
vectors) must never crash live inference - they return a safe
fallback (None, or an angle of 0.0) instead of raising or producing
NaN.
"""

import math

NUM_LANDMARKS = 21

# MediaPipe Hands landmark indices - see
# https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker
WRIST = 0
THUMB_CMC, THUMB_MCP, THUMB_IP, THUMB_TIP = 1, 2, 3, 4
INDEX_MCP, INDEX_PIP, INDEX_DIP, INDEX_TIP = 5, 6, 7, 8
MIDDLE_MCP, MIDDLE_PIP, MIDDLE_DIP, MIDDLE_TIP = 9, 10, 11, 12
RING_MCP, RING_PIP, RING_DIP, RING_TIP = 13, 14, 15, 16
PINKY_MCP, PINKY_PIP, PINKY_DIP, PINKY_TIP = 17, 18, 19, 20

# (mcp, pip, dip, tip) per non-thumb finger - used throughout for
# flexion-angle and extension calculations.
FINGER_CHAINS = {
    "index": (INDEX_MCP, INDEX_PIP, INDEX_DIP, INDEX_TIP),
    "middle": (MIDDLE_MCP, MIDDLE_PIP, MIDDLE_DIP, MIDDLE_TIP),
    "ring": (RING_MCP, RING_PIP, RING_DIP, RING_TIP),
    "pinky": (PINKY_MCP, PINKY_PIP, PINKY_DIP, PINKY_TIP),
}
# Thumb has a different joint structure (CMC instead of MCP, no true DIP) -
# handled with its own chain, per Phase 5's explicit instruction that the
# thumb needs separate logic.
THUMB_CHAIN = (THUMB_CMC, THUMB_MCP, THUMB_IP, THUMB_TIP)

FINGERTIPS = {
    "thumb": THUMB_TIP, "index": INDEX_TIP, "middle": MIDDLE_TIP,
    "ring": RING_TIP, "pinky": PINKY_TIP,
}


def points_from_flat(landmarks: list[float]) -> list[tuple[float, float, float]] | None:
    """
    landmarks: flat list of 63 floats (x0,y0,z0,...,x20,y20,z20).
    Returns 21 (x,y,z) tuples, or None if the input is malformed
    (wrong length, non-numeric) - callers must handle None rather than
    assume 21 points always come back.
    """
    if not landmarks or len(landmarks) != NUM_LANDMARKS * 3:
        return None
    try:
        return [
            (float(landmarks[i]), float(landmarks[i + 1]), float(landmarks[i + 2]))
            for i in range(0, len(landmarks), 3)
        ]
    except (TypeError, ValueError):
        return None


def distance(p1: tuple, p2: tuple, dims: int = 2) -> float:
    """Euclidean distance. dims=2 uses only (x,y) - the normalized z from
    MediaPipe is a much noisier depth estimate than x/y, so 2D distance
    is the safer default for shape comparisons; pass dims=3 explicitly
    when z genuinely matters."""
    if p1 is None or p2 is None:
        return 0.0
    diffs = [(p1[i] - p2[i]) ** 2 for i in range(dims)]
    return math.sqrt(sum(diffs))


def safe_angle(a: tuple, b: tuple, c: tuple) -> float:
    """
    Phase 4: the angle ABC (at vertex B, between rays B->A and B->C),
    in degrees, using (x,y) only (2D - see distance()'s docstring).

    Defensive against exactly the failure modes Phase 4 calls out:
      - zero-length vectors (A, B, or C coincide) -> returns 0.0
        rather than dividing by zero.
      - floating-point drift pushing cos(theta) slightly outside
        [-1, 1] (which would make math.acos raise ValueError) -> clamped.
      - NaN/invalid inputs -> returns 0.0 rather than propagating NaN
        into a downstream score.

    A returned 0.0 here is intentionally ambiguous with "the joint really
    is at an extreme fold" - callers that need to distinguish
    "degenerate input" from "a real 0-degree angle" should validate
    their points before calling this; in practice, normalized hand
    landmarks essentially never produce a real 0-degree joint angle, so
    this ambiguity has no observed effect on feedback quality.
    """
    if a is None or b is None or c is None:
        return 0.0

    v1 = (a[0] - b[0], a[1] - b[1])
    v2 = (c[0] - b[0], c[1] - b[1])

    mag1 = math.hypot(*v1)
    mag2 = math.hypot(*v2)
    if mag1 < 1e-9 or mag2 < 1e-9:
        return 0.0

    dot = v1[0] * v2[0] + v1[1] * v2[1]
    cos_theta = dot / (mag1 * mag2)
    cos_theta = max(-1.0, min(1.0, cos_theta))  # clip floating-point drift outside [-1, 1]

    if math.isnan(cos_theta):
        return 0.0

    return math.degrees(math.acos(cos_theta))


def finger_flexion_angles(points: list[tuple], finger: str) -> dict[str, float]:
    """
    Returns the two flexion angles for one non-thumb finger:
      - "mcp_angle": angle at the PIP joint (MCP->PIP->DIP) - the main
        knuckle-to-first-joint bend.
      - "dip_angle": angle at the DIP joint (PIP->DIP->TIP) - the second
        joint bend.
    180 degrees = perfectly straight; smaller = more curled.
    """
    if finger not in FINGER_CHAINS:
        return {"mcp_angle": 0.0, "dip_angle": 0.0}
    mcp, pip, dip, tip = FINGER_CHAINS[finger]
    return {
        "mcp_angle": safe_angle(points[mcp], points[pip], points[dip]),
        "dip_angle": safe_angle(points[pip], points[dip], points[tip]),
    }


def thumb_flexion_angles(points: list[tuple]) -> dict[str, float]:
    """Thumb's own joint structure (Phase 5: needs separate logic from the other fingers)."""
    cmc, mcp, ip, tip = THUMB_CHAIN
    return {
        "mcp_angle": safe_angle(points[cmc], points[mcp], points[ip]),
        "dip_angle": safe_angle(points[mcp], points[ip], points[tip]),
    }


def fingertip_distance(points: list[tuple], finger_a: str, finger_b: str) -> float:
    if finger_a not in FINGERTIPS or finger_b not in FINGERTIPS:
        return 0.0
    return distance(points[FINGERTIPS[finger_a]], points[FINGERTIPS[finger_b]])


def hand_span(points: list[tuple]) -> float:
    """Wrist-to-middle-MCP distance - already ~1.0 after normalize_row()'s
    scaling, but computed here (not assumed) as a sanity/reference value
    other features can be expressed relative to."""
    return distance(points[WRIST], points[MIDDLE_MCP])
