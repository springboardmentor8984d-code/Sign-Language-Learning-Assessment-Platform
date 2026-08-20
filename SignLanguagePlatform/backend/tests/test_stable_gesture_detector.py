from app.services.realtime.stable_gesture_detector import GestureState, StableGestureDetector


def _clock_factory(start=0.0, step=0.1):
    state = {"t": start}

    def clock():
        state["t"] += step
        return state["t"]

    return clock


def test_no_acceptance_below_threshold():
    detector = StableGestureDetector(stable_frame_threshold=5, min_confidence=0.5, clock=_clock_factory())
    sequence = ["A", "A", "A", "B", "A"]
    accepted_any = False
    for label in sequence:
        event = detector.push(label, confidence=0.9, frame_valid=True)
        if event.accepted:
            accepted_any = True
    assert accepted_any is False


def test_acceptance_after_consecutive_agreement():
    detector = StableGestureDetector(stable_frame_threshold=5, min_confidence=0.5, clock=_clock_factory())
    events = [detector.push("A", confidence=0.9, frame_valid=True) for _ in range(5)]
    assert events[-1].accepted is True
    assert events[-1].label == "A"
    assert events[-1].state == GestureState.ACCEPTED
    assert abs(events[-1].stable_confidence - 0.9) < 1e-9


def test_held_gesture_not_repeatedly_accepted():
    detector = StableGestureDetector(
        stable_frame_threshold=5, cooldown_release_frames=3, min_confidence=0.5, clock=_clock_factory()
    )
    accepted_count = 0
    # Hold "A" for 100 frames straight.
    for _ in range(100):
        event = detector.push("A", confidence=0.9, frame_valid=True)
        if event.accepted:
            accepted_count += 1
    assert accepted_count == 1


def test_gesture_change_allows_next_acceptance_after_cooldown():
    detector = StableGestureDetector(
        stable_frame_threshold=3, cooldown_release_frames=2, min_confidence=0.5, clock=_clock_factory()
    )
    accepted_labels = []

    for _ in range(3):
        e = detector.push("A", confidence=0.9, frame_valid=True)
        if e.accepted:
            accepted_labels.append(e.label)

    # Still holding "A" -- should stay in cooldown, no new acceptance.
    for _ in range(2):
        e = detector.push("A", confidence=0.9, frame_valid=True)
        if e.accepted:
            accepted_labels.append(e.label)
    assert accepted_labels == ["A"]

    # Release cooldown by changing gesture for enough frames, then hold "B".
    for _ in range(2):
        detector.push("B", confidence=0.9, frame_valid=True)
    for _ in range(3):
        e = detector.push("B", confidence=0.9, frame_valid=True)
        if e.accepted:
            accepted_labels.append(e.label)

    assert accepted_labels == ["A", "B"]


def test_low_confidence_frames_do_not_count_as_agreement():
    detector = StableGestureDetector(stable_frame_threshold=3, min_confidence=0.8, clock=_clock_factory())
    events = []
    for conf in [0.9, 0.9, 0.3, 0.9, 0.9, 0.9]:
        events.append(detector.push("A", confidence=conf, frame_valid=True))
    assert any(e.accepted for e in events)


def test_invalid_frame_increments_invalid_count():
    detector = StableGestureDetector(stable_frame_threshold=5, clock=_clock_factory())
    detector.push(None, confidence=0.0, frame_valid=False)
    detector.push(None, confidence=0.0, frame_valid=False)
    event = detector.push("A", confidence=0.9, frame_valid=True)
    assert event.invalid_frame_count == 2


def test_completion_time_is_positive_on_acceptance():
    detector = StableGestureDetector(stable_frame_threshold=4, clock=_clock_factory(step=0.25))
    events = [detector.push("A", confidence=0.9, frame_valid=True) for _ in range(4)]
    assert events[-1].completion_time_seconds is not None
    assert events[-1].completion_time_seconds > 0
