"""
Feature engineering for the ASL alphabet Random Forest model.

CRITICAL: this is a byte-for-byte port of the logic used in the training
notebook (Run01_production.ipynb, STEP 4). It must NOT be changed unless the
model is retrained and `feature_engineering_version` in model_metadata.json
is bumped -- otherwise inference-time features silently stop matching what
the model learned.

Pipeline, given the 21 raw (x, y, z) MediaPipe landmarks for one hand:

  1. Relative coordinates: subtract the wrist (landmark 0) from every point
     -> translation invariance.
  2. Scale normalization: divide by the distance between the wrist (0) and
     the middle-finger base (9) -> size invariance.
  3. Derive 26 named features from the normalized coordinates:
       - 9 Euclidean distances (wrist->5 fingertips, 4 adjacent fingertip pairs)
       - 14 joint angles in degrees (thumb x2, index/middle/ring/pinky x3 each)
       - 3 components of the normalized palm-normal vector

Raw/normalized (x, y, z) coordinates themselves are NOT part of the final
feature vector -- only the 26 derived features above are (this matches
`feature_columns.pkl` exactly, which the PredictionEngine uses as the
authoritative name-based ordering at inference time).
"""

from __future__ import annotations

from typing import Dict, List, Sequence, Tuple

import numpy as np

FINGERTIP_INDICES: Tuple[int, ...] = (4, 8, 12, 16, 20)  # thumb, index, middle, ring, pinky

# (p1, p2, p3) -> angle at p2, in degrees. Names match feature_columns.pkl exactly.
ANGLE_DEFINITIONS: Dict[str, Tuple[int, int, int]] = {
    "angle_thumb_mcp": (1, 2, 3),
    "angle_thumb_pip": (2, 3, 4),
    "angle_index_mcp": (0, 5, 6),
    "angle_index_pip": (5, 6, 7),
    "angle_index_dip": (6, 7, 8),
    "angle_middle_mcp": (0, 9, 10),
    "angle_middle_pip": (9, 10, 11),
    "angle_middle_dip": (10, 11, 12),
    "angle_ring_mcp": (0, 13, 14),
    "angle_ring_pip": (13, 14, 15),
    "angle_ring_dip": (14, 15, 16),
    "angle_pinky_mcp": (0, 17, 18),
    "angle_pinky_pip": (17, 18, 19),
    "angle_pinky_dip": (18, 19, 20),
}


class LandmarkValidationError(ValueError):
    """Raised when the supplied landmarks are not a valid 21x3 hand pose."""


def validate_landmarks(landmarks: Sequence[Sequence[float]]) -> np.ndarray:
    """Validate and coerce raw landmarks into a (21, 3) float array."""
    arr = np.asarray(landmarks, dtype=float)
    if arr.shape != (21, 3):
        raise LandmarkValidationError(
            f"Expected exactly 21 landmarks of (x, y, z), got shape {arr.shape}."
        )
    if not np.all(np.isfinite(arr)):
        raise LandmarkValidationError("Landmarks contain NaN/Inf values.")
    return arr


def normalize_landmarks(raw_landmarks: np.ndarray) -> np.ndarray:
    """Translate to wrist-relative coordinates, then scale-normalize by the
    wrist->middle-finger-base distance. Mirrors STEP 4 cells 2 & 3."""
    wrist = raw_landmarks[0]
    relative = raw_landmarks - wrist  # (21, 3)

    hand_scale = float(np.linalg.norm(relative[9] - relative[0]))
    if hand_scale == 0:
        hand_scale = 1e-6

    return relative / hand_scale


def _distance(points: np.ndarray, i: int, j: int) -> float:
    return float(np.linalg.norm(points[i] - points[j]))


def _angle_degrees(points: np.ndarray, p1: int, p2: int, p3: int) -> float:
    v1 = points[p1] - points[p2]
    v2 = points[p3] - points[p2]
    denom = np.linalg.norm(v1) * np.linalg.norm(v2)
    if denom == 0:
        cosine = 0.0
    else:
        cosine = float(np.dot(v1, v2) / denom)
    cosine = max(-1.0, min(1.0, cosine))
    return float(np.degrees(np.arccos(cosine)))


def _palm_normal(points: np.ndarray) -> Tuple[float, float, float]:
    vec_0_5 = points[5] - points[0]
    vec_0_17 = points[17] - points[0]
    normal = np.cross(vec_0_5, vec_0_17)
    magnitude = float(np.linalg.norm(normal))
    if magnitude == 0:
        magnitude = 1e-6
    normal = normal / magnitude
    return float(normal[0]), float(normal[1]), float(normal[2])


def compute_engineered_features(raw_landmarks: Sequence[Sequence[float]]) -> Dict[str, float]:
    """
    Given 21 raw (x, y, z) landmarks, return the 26 named engineered
    features exactly as produced by the training notebook.
    """
    validated = validate_landmarks(raw_landmarks)
    normalized = normalize_landmarks(validated)

    features: Dict[str, float] = {}

    # 9 distances
    for idx in FINGERTIP_INDICES:
        features[f"dist_0_to_{idx}"] = _distance(normalized, 0, idx)
    for i in range(len(FINGERTIP_INDICES) - 1):
        idx1, idx2 = FINGERTIP_INDICES[i], FINGERTIP_INDICES[i + 1]
        features[f"dist_{idx1}_to_{idx2}"] = _distance(normalized, idx1, idx2)

    # 14 angles
    for name, (p1, p2, p3) in ANGLE_DEFINITIONS.items():
        features[name] = _angle_degrees(normalized, p1, p2, p3)

    # 3 palm-normal components
    nx, ny, nz = _palm_normal(normalized)
    features["palm_normal_x"] = nx
    features["palm_normal_y"] = ny
    features["palm_normal_z"] = nz

    return features


def features_to_ordered_dataframe(features: Dict[str, float], feature_columns: List[str]):
    """
    Reorder a features dict into a single-row DataFrame with the exact
    column order/names the scaler and model were fit on. Using a DataFrame
    (not a bare ndarray) matches training-time preprocessing exactly, since
    `apply_scaler()` in the notebook always operated on named DataFrames.
    """
    import pandas as pd

    missing = [c for c in feature_columns if c not in features]
    if missing:
        raise LandmarkValidationError(f"Missing engineered features: {missing}")
    return pd.DataFrame([[features[col] for col in feature_columns]], columns=feature_columns)
