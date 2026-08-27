from app.services.feedback.realtime_rules import PipelineFeedbackState, evaluate_rules


def test_no_person_triggers_no_person_rule_only():
    state = PipelineFeedbackState(person_detected=False)
    items = evaluate_rules(state)
    codes = [i.code for i in items]
    assert "NO_PERSON" in codes


def test_no_hand_when_person_present():
    state = PipelineFeedbackState(person_detected=True, hand_detected=False)
    items = evaluate_rules(state)
    codes = [i.code for i in items]
    assert "NO_HAND" in codes
    assert "NO_PERSON" not in codes


def test_partial_hand_rule():
    state = PipelineFeedbackState(hand_detected=True, hand_complete=False)
    items = evaluate_rules(state)
    codes = [i.code for i in items]
    assert "PARTIAL_HAND" in codes


def test_low_stability_rule_triggers_below_threshold():
    state = PipelineFeedbackState(gesture_stability_score=40.0, low_stability_threshold=55.0)
    items = evaluate_rules(state)
    codes = [i.code for i in items]
    assert "LOW_STABILITY" in codes


def test_low_stability_rule_does_not_trigger_above_threshold():
    state = PipelineFeedbackState(gesture_stability_score=90.0, low_stability_threshold=55.0)
    items = evaluate_rules(state)
    codes = [i.code for i in items]
    assert "LOW_STABILITY" not in codes


def test_correct_gesture_rule():
    state = PipelineFeedbackState(is_correct=True, stable_confidence=0.92)
    items = evaluate_rules(state)
    codes = [i.code for i in items]
    assert "CORRECT" in codes


def test_incorrect_gesture_rule():
    state = PipelineFeedbackState(is_correct=False)
    items = evaluate_rules(state)
    codes = [i.code for i in items]
    assert "INCORRECT" in codes


def test_slow_gesture_rule():
    state = PipelineFeedbackState(completion_time_seconds=6.0, slow_gesture_threshold_seconds=4.0)
    items = evaluate_rules(state)
    codes = [i.code for i in items]
    assert "SLOW_GESTURE" in codes


def test_all_good_state_only_yields_correctness_rule():
    state = PipelineFeedbackState(
        person_detected=True,
        hand_detected=True,
        hand_complete=True,
        body_visible=True,
        multiple_people=False,
        hand_centered=True,
        gesture_stability_score=95.0,
        completion_time_seconds=1.0,
        stable_confidence=0.95,
        is_correct=True,
    )
    items = evaluate_rules(state)
    codes = [i.code for i in items]
    assert codes == ["CORRECT"]
