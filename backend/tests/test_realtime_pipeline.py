from app.ai.ml.inference.realtime_pipeline import RealtimeGestureSession


def test_temporal_buffer_is_bounded():
    session = RealtimeGestureSession(buffer_size=5, stability_frames=3)
    for i in range(20):
        session.landmark_buffer.append([float(i)] * 63)
    assert len(session.landmark_buffer) == 5


def test_temporal_buffer_discards_oldest_first():
    session = RealtimeGestureSession(buffer_size=3, stability_frames=3)
    for i in range(5):
        session.landmark_buffer.append([float(i)])
    # After pushing 0,1,2,3,4 into a maxlen=3 buffer, only the most recent
    # 3 (2,3,4) should remain, oldest-first-evicted, chronological order kept.
    assert list(session.landmark_buffer) == [[2.0], [3.0], [4.0]]


def test_stability_requires_matching_consecutive_frames():
    session = RealtimeGestureSession(stability_frames=3, confidence_threshold=0.5)
    session.prediction_window.append(("A", 0.9))
    session.prediction_window.append(("A", 0.9))
    stable, confidence = session._check_stability()
    assert stable is None  # only 2 of 3 required frames so far

    session.prediction_window.append(("A", 0.9))
    stable, confidence = session._check_stability()
    assert stable == "A"
    assert confidence == 0.9


def test_rapid_gesture_changes_do_not_stabilize():
    session = RealtimeGestureSession(stability_frames=3, confidence_threshold=0.5)
    session.prediction_window.append(("A", 0.9))
    session.prediction_window.append(("B", 0.9))
    session.prediction_window.append(("C", 0.9))
    stable, confidence = session._check_stability()
    assert stable is None


def test_confidence_threshold_blocks_low_confidence_stability():
    session = RealtimeGestureSession(stability_frames=3, confidence_threshold=0.8)
    for _ in range(3):
        session.prediction_window.append(("A", 0.5))  # below threshold
    stable, confidence = session._check_stability()
    assert stable is None


def test_confidence_above_threshold_allows_stability():
    session = RealtimeGestureSession(stability_frames=3, confidence_threshold=0.8)
    for _ in range(3):
        session.prediction_window.append(("A", 0.95))
    stable, confidence = session._check_stability()
    assert stable == "A"
    assert confidence == 0.95


def test_get_stability_score_is_1_when_no_unstable_frames():
    session = RealtimeGestureSession(stability_frames=3)
    session.prediction_window.append(("A", 0.9))
    assert session.get_stability_score() == 1.0


def test_get_stability_score_drops_with_unstable_frames():
    session = RealtimeGestureSession(stability_frames=3)
    session.prediction_window.append(("A", 0.9))
    session.unstable_frame_count = 3
    score = session.get_stability_score()
    assert 0.0 <= score < 1.0
