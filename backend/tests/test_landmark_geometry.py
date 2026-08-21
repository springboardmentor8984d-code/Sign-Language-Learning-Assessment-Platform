import math

from app.ai.assessment import landmark_geometry as geo


def test_safe_angle_right_angle():
    a, b, c = (1.0, 0.0, 0.0), (0.0, 0.0, 0.0), (0.0, 1.0, 0.0)
    assert math.isclose(geo.safe_angle(a, b, c), 90.0, abs_tol=1e-6)


def test_safe_angle_straight_line():
    a, b, c = (-1.0, 0.0, 0.0), (0.0, 0.0, 0.0), (1.0, 0.0, 0.0)
    assert math.isclose(geo.safe_angle(a, b, c), 180.0, abs_tol=1e-6)


def test_safe_angle_zero_length_vector_returns_zero_not_crash():
    a, b, c = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0), (1.0, 0.0, 0.0)  # a == b: zero-length vector
    assert geo.safe_angle(a, b, c) == 0.0


def test_safe_angle_all_points_identical():
    p = (0.5, 0.5, 0.0)
    assert geo.safe_angle(p, p, p) == 0.0


def test_safe_angle_handles_none_points():
    assert geo.safe_angle(None, (0, 0, 0), (1, 1, 1)) == 0.0
    assert geo.safe_angle((0, 0, 0), None, (1, 1, 1)) == 0.0


def test_safe_angle_never_produces_nan():
    # A near-degenerate but non-zero triangle that could push cos(theta)
    # just outside [-1, 1] due to floating point - must clamp, not crash.
    a, b, c = (1e-10, 0.0, 0.0), (0.0, 0.0, 0.0), (2e-10, 0.0, 0.0)
    result = geo.safe_angle(a, b, c)
    assert not math.isnan(result)


def test_points_from_flat_rejects_wrong_length():
    assert geo.points_from_flat([1.0, 2.0, 3.0]) is None  # 3 values, not 63
    assert geo.points_from_flat([]) is None
    assert geo.points_from_flat(None) is None


def test_points_from_flat_rejects_non_numeric():
    bad = ["not", "a", "number"] * 21
    assert geo.points_from_flat(bad) is None


def test_points_from_flat_valid_input():
    flat = [float(i) for i in range(63)]
    points = geo.points_from_flat(flat)
    assert len(points) == 21
    assert points[0] == (0.0, 1.0, 2.0)


def test_distance_basic():
    assert geo.distance((0, 0, 0), (3, 4, 0)) == 5.0


def test_distance_handles_none():
    assert geo.distance(None, (1, 1, 1)) == 0.0


def test_finger_flexion_angles_straight_finger():
    """A perfectly straight finger (MCP, PIP, DIP, TIP colinear) should read ~180 degrees."""
    points = [(0.0, 0.0, 0.0)] * 21
    points[geo.INDEX_MCP] = (0.0, 0.0, 0.0)
    points[geo.INDEX_PIP] = (0.0, 1.0, 0.0)
    points[geo.INDEX_DIP] = (0.0, 2.0, 0.0)
    points[geo.INDEX_TIP] = (0.0, 3.0, 0.0)
    angles = geo.finger_flexion_angles(points, "index")
    assert math.isclose(angles["mcp_angle"], 180.0, abs_tol=1e-6)
    assert math.isclose(angles["dip_angle"], 180.0, abs_tol=1e-6)


def test_finger_flexion_angles_bent_finger():
    """A finger bent 90 degrees at the PIP joint."""
    points = [(0.0, 0.0, 0.0)] * 21
    points[geo.INDEX_MCP] = (0.0, 0.0, 0.0)
    points[geo.INDEX_PIP] = (0.0, 1.0, 0.0)
    points[geo.INDEX_DIP] = (1.0, 1.0, 0.0)  # bent 90 degrees
    points[geo.INDEX_TIP] = (1.0, 1.0, 0.0)  # degenerate on purpose - must not crash
    angles = geo.finger_flexion_angles(points, "index")
    assert math.isclose(angles["mcp_angle"], 90.0, abs_tol=1e-6)
    assert angles["dip_angle"] == 0.0  # degenerate DIP->TIP handled safely


def test_finger_flexion_angles_unknown_finger_returns_safe_default():
    points = [(0.0, 0.0, 0.0)] * 21
    assert geo.finger_flexion_angles(points, "not_a_finger") == {"mcp_angle": 0.0, "dip_angle": 0.0}


def test_hand_span_and_fingertip_distance():
    points = [(0.0, 0.0, 0.0)] * 21
    points[geo.WRIST] = (0.0, 0.0, 0.0)
    points[geo.MIDDLE_MCP] = (0.0, 2.0, 0.0)
    assert geo.hand_span(points) == 2.0
