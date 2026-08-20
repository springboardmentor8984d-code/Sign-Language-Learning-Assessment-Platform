from app.services.realtime.temporal_buffer import TemporalLandmarkBuffer, flatten_landmarks


def _fake_hand(offset: float) -> list:
    return [(offset + i * 0.01, offset + i * 0.02, 0.0) for i in range(21)]


def test_flatten_landmarks_length():
    vec = flatten_landmarks(_fake_hand(0.1))
    assert len(vec) == 63


def test_buffer_fifo_eviction():
    buf = TemporalLandmarkBuffer(max_size=3)
    for i in range(5):
        buf.push(_fake_hand(i * 0.1))
    assert len(buf) == 3
    assert buf.is_full()
    seq = buf.get_sequence()
    # Oldest two (0, 1) should have been evicted; frames 2,3,4 remain.
    assert seq[0][0] == 0.2  # frame index 2's first x value


def test_buffer_clear():
    buf = TemporalLandmarkBuffer(max_size=5)
    buf.push(_fake_hand(0.1))
    buf.clear()
    assert len(buf) == 0
    assert buf.latest() is None


def test_buffer_get_landmark_frames_roundtrip():
    buf = TemporalLandmarkBuffer(max_size=5)
    hand = _fake_hand(0.2)
    buf.push(hand)
    frames = buf.get_landmark_frames()
    assert len(frames) == 1
    assert len(frames[0]) == 21
    assert abs(frames[0][0][0] - hand[0][0]) < 1e-9


def test_buffer_rejects_invalid_size():
    try:
        TemporalLandmarkBuffer(max_size=0)
        assert False, "expected ValueError"
    except ValueError:
        pass
