from backend.app.ai.engine.ai_engine import AIEngine
from backend.app.ai.assessment.assessment_result import AssessmentResult


class AssessmentService:

    def __init__(self):

        self.ai_engine = AIEngine()

    # --------------------------------------------------

    def generate_feedback(
        self,
        correct,
        confidence
    ):

        if correct:

            if confidence >= 0.95:
                return "Excellent"

            elif confidence >= 0.85:
                return "Very Good"

            elif confidence >= 0.70:
                return "Good"

            else:
                return "Correct, but confidence is low."

        return "Incorrect gesture. Please try again."

    # --------------------------------------------------

    def assess(
        self,
        frame,
        expected_gesture
    ):

        prediction = self.ai_engine.predict(
            frame
        )

        correct = (
            prediction.gesture == expected_gesture
        )

        score = int(
            prediction.confidence * 100
        )

        feedback = self.generate_feedback(
            correct,
            prediction.confidence
        )

        return AssessmentResult(

            expected_gesture=expected_gesture,

            predicted_gesture=prediction.gesture,

            correct=correct,

            confidence=prediction.confidence,

            score=score,

            feedback=feedback,

            model_version=prediction.model_version,

            inference_time_ms=prediction.inference_time_ms

        )