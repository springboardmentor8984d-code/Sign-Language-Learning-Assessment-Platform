"""
feedback_engine.py
---------------------
Task 1 (Yesterday): Feedback Engine.

Workflow: Expected Gesture -> Predicted Gesture -> Landmark Comparison
-> Rule Evaluation -> Feedback Generator.

Design for extensibility: each rule is a small independent function
registered in RULES below. Adding a new rule means writing a new
function and appending it to the list - existing rules are never
touched. Every rule gets the same inputs and returns either None (no
issue) or a feedback message string.
"""

from app.services.finger_state import get_finger_states

FINGER_LABELS = {
    "thumb": "thumb", "index": "index finger", "middle": "middle finger",
    "ring": "ring finger", "pinky": "pinky finger",
}


# --------------------------------------------------------------------------
# Individual rules. Each: (expected_sign, predicted_sign, correct,
# actual_finger_states, expected_finger_states) -> str | None
# --------------------------------------------------------------------------
def rule_wrong_gesture(expected_sign, predicted_sign, correct, actual_states, expected_states):
    if not correct:
        return f"You signed '{predicted_sign}' but the expected letter was '{expected_sign}'."
    return None


def rule_finger_deviations(expected_sign, predicted_sign, correct, actual_states, expected_states):
    if not expected_states:
        return None  # no reference shape known for this lesson yet

    deviations = []
    for finger, expected in expected_states.items():
        actual = actual_states.get(finger)
        if actual and actual != expected:
            label = FINGER_LABELS.get(finger, finger)
            if expected == "extended":
                deviations.append(f"try straightening your {label}")
            else:
                deviations.append(f"try curling your {label} in more")

    if deviations:
        return "Hand shape tip: " + "; ".join(deviations) + "."
    return None


def rule_all_correct(expected_sign, predicted_sign, correct, actual_states, expected_states):
    if correct:
        return f"Nice work - '{expected_sign}' looked correct."
    return None


# Registered rules, evaluated in order. To add a new rule: write a
# function with the same signature above, then add it here.
RULES = [
    rule_wrong_gesture,
    rule_finger_deviations,
    rule_all_correct,
]


def generate_feedback(expected_sign: str, predicted_sign: str, correct: bool,
                       landmarks: list[float] | None, expected_fingers: dict[str, str]) -> dict:
    """
    Returns:
      {
        "messages": [str, ...],
        "actual_finger_states": {...} | None,
      }
    """
    actual_states = get_finger_states(landmarks) if landmarks else {}

    messages = []
    for rule in RULES:
        message = rule(expected_sign, predicted_sign, correct, actual_states, expected_fingers)
        if message:
            messages.append(message)

    return {
        "messages": messages,
        "actual_finger_states": actual_states or None,
    }
