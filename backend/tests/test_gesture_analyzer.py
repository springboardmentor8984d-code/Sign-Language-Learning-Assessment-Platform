from app.ai.assessment import gesture_analyzer


def _flat_landmarks_from_points(points_dict, default=(0.0, 0.0, 0.0)):
    flat = list(default) * 21
    for idx, point in points_dict.items():
        flat[idx * 3:idx * 3 + 3] = point
    return flat


def test_get_finger_states_all_extended():
    from app.ai.assessment import landmark_geometry as geo
    points = {
        geo.WRIST: (0, 0, 0),
        geo.INDEX_MCP: (0, 1, 0), geo.INDEX_PIP: (0, 2, 0), geo.INDEX_DIP: (0, 3, 0), geo.INDEX_TIP: (0, 4, 0),
        geo.MIDDLE_MCP: (0.2, 1, 0), geo.MIDDLE_PIP: (0.2, 2, 0), geo.MIDDLE_DIP: (0.2, 3, 0), geo.MIDDLE_TIP: (0.2, 4, 0),
        geo.RING_MCP: (0.4, 1, 0), geo.RING_PIP: (0.4, 2, 0), geo.RING_DIP: (0.4, 3, 0), geo.RING_TIP: (0.4, 4, 0),
        geo.PINKY_MCP: (0.6, 1, 0), geo.PINKY_PIP: (0.6, 2, 0), geo.PINKY_DIP: (0.6, 3, 0), geo.PINKY_TIP: (0.6, 4, 0),
    }
    flat = _flat_landmarks_from_points(points)
    states = gesture_analyzer.get_finger_states(flat)
    for finger in ("index", "middle", "ring", "pinky"):
        assert states[finger]["state"] == "extended"


def test_get_finger_states_bent():
    from app.ai.assessment import landmark_geometry as geo
    import math
    # MCP=(0,1), PIP=(0,2): v1 = MCP-PIP = (0,-1).
    # Pick DIP so that v2 = DIP-PIP = (sin45, -cos45) ~ (0.707,-0.707);
    # dot(v1,v2) = 0.707 with both unit vectors -> angle = 45 degrees exactly.
    dip = (round(math.sin(math.radians(45)), 6), 2 - round(math.cos(math.radians(45)), 6), 0)
    points = {
        geo.WRIST: (0, 0, 0),
        geo.INDEX_MCP: (0, 1, 0), geo.INDEX_PIP: (0, 2, 0),
        geo.INDEX_DIP: dip, geo.INDEX_TIP: dip,
    }
    flat = _flat_landmarks_from_points(points)
    states = gesture_analyzer.get_finger_states(flat)
    assert math.isclose(states["index"]["mcp_angle"], 45.0, abs_tol=1.0)
    assert states["index"]["state"] == "bent"


def test_get_finger_states_uses_custom_thresholds():
    from app.ai.assessment import landmark_geometry as geo
    points = {
        geo.WRIST: (0, 0, 0),
        geo.INDEX_MCP: (0, 1, 0), geo.INDEX_PIP: (0, 2, 0), geo.INDEX_DIP: (0.3, 2, 0), geo.INDEX_TIP: (0.6, 2, 0),
    }
    flat = _flat_landmarks_from_points(points)
    # With very lenient thresholds, even a moderately bent finger reads as "extended".
    lenient = {"bent_max": 1.0, "partial_max": 2.0}
    states = gesture_analyzer.get_finger_states(flat, thresholds=lenient)
    assert states["index"]["state"] == "extended"


def test_get_finger_states_malformed_landmarks_returns_empty_not_crash():
    assert gesture_analyzer.get_finger_states([1.0, 2.0]) == {}


def test_compute_geometric_features_malformed_returns_none():
    assert gesture_analyzer.compute_geometric_features([1.0, 2.0, 3.0]) is None


def test_compute_geometric_features_returns_expected_keys():
    flat = [0.01 * i for i in range(63)]
    features = gesture_analyzer.compute_geometric_features(flat)
    assert features is not None
    for finger in ("thumb", "index", "middle", "ring", "pinky"):
        assert f"{finger}_mcp_angle" in features
        assert f"{finger}_dip_angle" in features
    assert "dist_thumb_index" in features
    assert "finger_spread" in features
    assert "thumb_to_palm_distance" in features


def test_hand_orientation_malformed_returns_none_values():
    result = gesture_analyzer.hand_orientation([1.0, 2.0])
    assert result["wrist_to_middle_angle_deg"] is None


def test_hand_orientation_valid_landmarks():
    from app.ai.assessment import landmark_geometry as geo
    points = {geo.WRIST: (0, 0, 0), geo.MIDDLE_MCP: (0, -1, 0),  # pointing "up" in image space
              geo.INDEX_MCP: (-0.5, -1, 0), geo.PINKY_MCP: (0.5, -1, 0)}
    flat = _flat_landmarks_from_points(points)
    result = gesture_analyzer.hand_orientation(flat)
    assert result["wrist_to_middle_angle_deg"] is not None
    assert 80 <= result["wrist_to_middle_angle_deg"] <= 100  # roughly "pointing up" (~90 degrees)


def test_real_letter_a_sample_has_curled_fingers():
    """Sanity check against a REAL training sample (not synthetic) -
    letter A is a closed fist, so index/middle/ring MCP angles must be
    small (curled), and the thumb should be relatively extended
    (resting alongside, not curled into the palm)."""
    import pandas as pd
    from pathlib import Path
    train_csv = Path(__file__).resolve().parents[2] / "reports" / "train.csv"
    if not train_csv.exists():
        import pytest
        pytest.skip("reports/train.csv not available in this environment")

    df = pd.read_csv(train_csv)
    feature_cols = [c for c in df.columns if c != "label"]
    row = df[df["label"] == "A"].iloc[0]
    features = gesture_analyzer.compute_geometric_features(row[feature_cols].tolist())

    assert features["index_mcp_angle"] < 60
    assert features["middle_mcp_angle"] < 60
    assert features["thumb_mcp_angle"] > 100
