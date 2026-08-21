"""
finger_state.py
------------------
Determines, per finger, whether it looks EXTENDED or CURLED, using a
distance-based heuristic on the 21 landmarks: a finger is considered
extended if its tip is meaningfully farther from the wrist than its
base knuckle (MCP) is - a straightened finger reaches further out
than a bent one.

This is intentionally simple (a real system would look at joint
angles, not just distances) - it is documented as a heuristic, not a
precise anatomical model. It is good enough to drive human-readable
feedback like "your index finger looks bent - try straightening it."
"""

import math

WRIST_ID = 0

# (tip_id, mcp_id) for each finger. Thumb uses its own joint IDs
# (MediaPipe's thumb has no true "MCP" in the same sense as other
# fingers, so we use the joint closest to that role).
FINGER_JOINTS = {
    "thumb": (4, 2),
    "index": (8, 5),
    "middle": (12, 9),
    "ring": (16, 13),
    "pinky": (20, 17),
}

EXTENDED_MARGIN = 1.15  # tip must be at least 15% farther from wrist than the MCP to count as "extended"


def _distance(p1, p2) -> float:
    return math.sqrt((p1[0] - p2[0]) ** 2 + (p1[1] - p2[1]) ** 2)


def get_finger_states(landmarks: list[float]) -> dict[str, str]:
    """
    landmarks: flat list of 63 values (x0,y0,z0,...,x20,y20,z20), as
    produced by predictor.py (already normalized wrist-relative).

    Returns {"thumb": "extended"|"curled", "index": ..., ...}
    """
    coords = [landmarks[i:i + 2] for i in range(0, len(landmarks), 3)]  # just x,y per point
    wrist = coords[WRIST_ID]

    states = {}
    for finger, (tip_id, mcp_id) in FINGER_JOINTS.items():
        tip_dist = _distance(coords[tip_id], wrist)
        mcp_dist = _distance(coords[mcp_id], wrist)
        states[finger] = "extended" if tip_dist > mcp_dist * EXTENDED_MARGIN else "curled"

    return states
