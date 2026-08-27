from app.services.realtime.assessment_scoring import (
    compute_hand_shape_score,
    compute_overall_assessment_score,
    compute_timing_score,
    score_breakdown,
)
from app.services.realtime.stability_scoring import compute_gesture_stability_score


def _still_sequence(n=10):
    base = [0.1 * i for i in range(63)]
    return [list(base) for _ in range(n)]


def _shaky_sequence(n=10):
    seq = []
    for i in range(n):
        offset = 0.5 if i % 2 == 0 else -0.5
        seq.append([0.1 * j + offset for j in range(63)])
    return seq


def test_stability_score_perfectly_still_is_100():
    score = compute_gesture_stability_score(_still_sequence())
    assert score == 100.0


def test_stability_score_shaky_is_low():
    score = compute_gesture_stability_score(_shaky_sequence())
    assert score < 20.0


def test_stability_score_handles_fewer_than_two_frames():
    assert compute_gesture_stability_score([]) == 100.0
    assert compute_gesture_stability_score([[0.1] * 63]) == 100.0


def test_stability_score_ignores_nan_frames():
    seq = _still_sequence()
    seq[3] = [float("nan")] * 63
    score = compute_gesture_stability_score(seq)
    assert 0.0 <= score <= 100.0


def test_hand_shape_score_correct_uses_confidence():
    score = compute_hand_shape_score(is_correct=True, stable_confidence=0.87)
    assert abs(score - 87.0) < 1e-6


def test_hand_shape_score_incorrect_uses_expected_label_probability():
    score = compute_hand_shape_score(
        is_correct=False, stable_confidence=0.9, expected_label_probability=0.3
    )
    assert abs(score - 30.0) < 1e-6


def test_hand_shape_score_incorrect_without_evidence_is_zero():
    score = compute_hand_shape_score(is_correct=False, stable_confidence=0.9)
    assert score == 0.0


def test_timing_score_ideal_is_full_marks():
    assert compute_timing_score(1.0) == 100.0
    assert compute_timing_score(None) == 100.0


def test_timing_score_decays_and_bottoms_out():
    assert compute_timing_score(10.0) == 0.0
    mid = compute_timing_score(3.0)
    assert 0.0 < mid < 100.0


def test_overall_score_within_bounds():
    score = compute_overall_assessment_score(
        hand_shape_score=80.0, stable_confidence=0.9, timing_score=100.0, gesture_stability_score=90.0
    )
    assert 0.0 <= score <= 100.0


def test_score_breakdown_correct_attempt():
    result = score_breakdown(
        is_correct=True, stable_confidence=0.95, completion_time_seconds=1.2, gesture_stability_score=95.0
    )
    assert result["hand_shape_score"] > 90
    assert result["overall_assessment_score"] > 80
