class AssessmentEngine:

    def evaluate(
        self,
        expected_gesture: str,
        prediction_result,
        gesture_stability: float = 1.0,
        unstable_frames: int = 0
    ) -> dict:

        if not expected_gesture:
            raise ValueError("Expected gesture cannot be empty.")

        expected_gesture = expected_gesture.strip().upper()
        predicted_gesture = prediction_result.gesture.strip().upper()

        is_correct = (expected_gesture == predicted_gesture)
        confidence = float(prediction_result.confidence)
        inference_time = float(prediction_result.inference_time_ms)

        # ----------------------------------------------------
        # Deterministic Overall Score Calculation (0 - 100)
        # Weighting: Correctness 40%, Confidence 30%, Stability 20%, Timing 10%
        # ----------------------------------------------------
        correctness_score = 100.0 if is_correct else 0.0
        confidence_score = min(100.0, max(0.0, confidence * 100.0))
        stability_score = min(100.0, max(0.0, gesture_stability * 100.0))

        # Timing score: <= 500ms -> 100%, up to 2000ms -> scales down to 50%
        if inference_time <= 500.0:
            timing_score = 100.0
        elif inference_time <= 2000.0:
            timing_score = max(50.0, 100.0 - ((inference_time - 500.0) / 30.0))
        else:
            timing_score = 50.0

        overall_score = round(
            (correctness_score * 0.40) +
            (confidence_score * 0.30) +
            (stability_score * 0.20) +
            (timing_score * 0.10),
            2
        )

        return {
            "expected_gesture": expected_gesture,
            "predicted_gesture": predicted_gesture,
            "correct": is_correct,
            "confidence": confidence,
            "model_version": prediction_result.model_version,
            "inference_time_ms": inference_time,
            "gesture_stability": round(gesture_stability, 4),
            "unstable_frames": unstable_frames,
            "overall_score": overall_score
        }