"""
normalization.py
------------------
Single source of truth for landmark normalization (wrist-relative +
hand-size scaling). Used by BOTH:
  - preprocessing/normalize_landmarks.py (offline, builds normalized_landmarks.csv)
  - ai/ml/inference/predictor.py (live, normalizes one frame at prediction time)

This guarantees training-time and inference-time normalization can
never silently drift apart, since they call the exact same function.
"""

import math

NUM_LANDMARKS = 21
WRIST_ID = 0
MIDDLE_MCP_ID = 9


def normalize_row(values: list[float]) -> list[float]:
    """values: 63 raw floats (x0,y0,z0,...,x20,y20,z20). Returns 63 normalized floats."""
    coords = [values[i:i + 3] for i in range(0, len(values), 3)]
    wrist = coords[WRIST_ID]
    ref = coords[MIDDLE_MCP_ID]

    scale = math.sqrt((ref[0] - wrist[0]) ** 2 + (ref[1] - wrist[1]) ** 2)
    if scale == 0:
        scale = 1e-6

    normalized = []
    for x, y, z in coords:
        normalized.extend([
            round((x - wrist[0]) / scale, 5),
            round((y - wrist[1]) / scale, 5),
            round(z - wrist[2], 5),
        ])
    return normalized
