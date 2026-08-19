from backend.app.ai.learning.assessment_engine import (
    AssessmentEngine
)

from backend.app.ai.engine.prediction_result import (
    PredictionResult
)


def main():

    prediction = PredictionResult(

        gesture="A",

        confidence=0.98,

        model_version="1.0.0",

        inference_time_ms=5.2

    )

    assessment_engine = AssessmentEngine()

    result = assessment_engine.evaluate(

        expected_gesture="A",

        prediction_result=prediction

    )

    print("\nAssessment Result")

    print("-" * 50)

    print(

        f"Expected Gesture   : "

        f"{result['expected_gesture']}"

    )

    print(

        f"Predicted Gesture  : "

        f"{result['predicted_gesture']}"

    )

    print(

        f"Result             : "

        f"{'✓ Correct' if result['correct'] else '✗ Incorrect'}"

    )

    print(

        f"Confidence         : "

        f"{result['confidence']}"

    )

    print(

        f"Inference Time     : "

        f"{result['inference_time_ms']} ms"

    )


if __name__ == "__main__":

    main()