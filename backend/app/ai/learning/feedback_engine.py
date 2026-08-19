"""
Rule-Based Intelligent Feedback Engine.
Generates deterministic feedback based on actual landmark validation,
gesture stability, timing, and prediction confidence metrics.
Does NOT generate random text.
"""


class FeedbackEngine:

    def generate_feedback(
        self,
        validation_status: str = "VALID",
        confidence: float = 0.0,
        is_correct: bool = False,
        gesture_stability: float = 1.0,
        unstable_frames: int = 0,
        time_to_complete_ms: float = 0.0,
        expected_gesture: str = "",
        predicted_gesture: str = ""
    ) -> dict:
        """
        Generates actionable, rule-based feedback for the learner.

        Returns:
            dict containing primary message, severity ('success', 'warning', 'info'),
            and detailed recommendations.
        """
        feedback_messages = []
        severity = "info"

        # ----------------------------------------------------
        # 1. Validation Failures
        # ----------------------------------------------------
        if validation_status == "NO_HAND":
            return {
                "message": "No hand detected. Position your hand clearly in front of the camera.",
                "severity": "warning",
                "suggestions": [
                    "Ensure adequate lighting.",
                    "Keep your hand centered within the camera view.",
                    "Avoid background clutter matching skin tones."
                ]
            }

        if validation_status == "MULTIPLE_HANDS":
            return {
                "message": "Multiple hands detected. Only one hand should be visible for single-hand gestures.",
                "severity": "warning",
                "suggestions": [
                    "Keep your non-signing hand outside the camera frame."
                ]
            }

        if validation_status == "INCOMPLETE_HAND" or validation_status == "INVALID_LANDMARKS":
            return {
                "message": "Hand partially obscured or landmarks incomplete.",
                "severity": "warning",
                "suggestions": [
                    "Move your hand slightly back from the camera.",
                    "Ensure all fingers are within the camera frame."
                ]
            }

        # ----------------------------------------------------
        # 2. Stability & Timing Feedback
        # ----------------------------------------------------
        if unstable_frames > 3 or gesture_stability < 0.70:
            feedback_messages.append(
                "Your hand moved before the prediction stabilized. Hold your posture steady."
            )

        if time_to_complete_ms > 0 and time_to_complete_ms < 300:
            feedback_messages.append(
                "Gesture was released too quickly. Hold the sign slightly longer."
            )

        # ----------------------------------------------------
        # 3. Confidence & Correctness Feedback
        # ----------------------------------------------------
        if is_correct:
            severity = "success"
            if confidence >= 0.85 and gesture_stability >= 0.85:
                message = f"Excellent! Your sign for '{expected_gesture}' was clear, steady, and highly accurate."
            else:
                message = f"Correct! Good job forming the letter '{expected_gesture}'."
                if confidence < 0.75:
                    feedback_messages.append("Try refining finger posture to boost confidence.")
        else:
            severity = "warning"
            if predicted_gesture and predicted_gesture not in ["NO HAND DETECTED", "UNKNOWN"]:
                message = f"Sign evaluated as '{predicted_gesture}', but expected '{expected_gesture}'."
                feedback_messages.append(f"Review the reference sign image for '{expected_gesture}'.")
            else:
                message = f"Could not confidently recognize sign for '{expected_gesture}'."
                feedback_messages.append("Ensure your fingers match the reference hand shape.")

        if confidence < 0.60:
            feedback_messages.append("Hold the gesture firmly in center frame.")

        return {
            "message": message,
            "severity": severity,
            "suggestions": feedback_messages
        }
