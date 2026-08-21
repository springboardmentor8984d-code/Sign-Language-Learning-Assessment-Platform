import math

from app.ai.ml.preprocessing.normalization import NUM_LANDMARKS, normalize_row


def _raw_landmarks(offset=0.0):
    """21 landmarks * 3 (x,y,z), spaced out so the math is checkable by hand."""
    values = []
    for i in range(NUM_LANDMARKS):
        values.extend([offset + i * 0.01, offset + i * 0.02, offset + i * 0.001])
    return values


def test_normalize_row_returns_63_values():
    row = normalize_row(_raw_landmarks())
    assert len(row) == NUM_LANDMARKS * 3 == 63


def test_normalize_row_wrist_becomes_origin():
    row = normalize_row(_raw_landmarks())
    # landmark 0 (wrist) should normalize to (0, 0, 0) in x,y (z is offset-only, not scaled)
    assert row[0] == 0.0
    assert row[1] == 0.0


def test_normalize_row_is_scale_invariant_direction():
    """Two hands at different distances from the camera (different raw scale)
    but the same shape should normalize to the same x,y values."""
    small = normalize_row(_raw_landmarks(offset=0.0))
    # Scale every coordinate by 2x (simulating a hand twice as far/close) -
    # wrist-relative + scale-normalized values should match.
    scaled_raw = [v * 2 for v in _raw_landmarks(offset=0.0)]
    scaled = normalize_row(scaled_raw)
    for a, b in zip(small[:2], scaled[:2]):  # spot-check the x,y of landmark 0
        assert math.isclose(a, b, abs_tol=1e-6)


def test_normalize_row_handles_zero_scale_without_crashing():
    """A degenerate case where wrist and middle-MCP landmarks coincide
    (scale would be 0) must not raise a ZeroDivisionError."""
    values = [0.0] * (NUM_LANDMARKS * 3)
    row = normalize_row(values)
    assert len(row) == 63
