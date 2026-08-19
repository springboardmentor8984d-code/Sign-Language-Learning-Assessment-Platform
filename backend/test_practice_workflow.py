from backend.app.ai.learning.practice_workflow import (
    PracticeWorkflow
)

from backend.app.ai.engine.prediction_result import (
    PredictionResult
)


def main():

    workflow = PracticeWorkflow(
        "Aravinthaa"
    )

    print("\nStarting Practice")
    print("-" * 50)

    # -----------------------------------------
    # START PRACTICE
    # -----------------------------------------

    workflow.start_practice(
        "A"
    )

    print("\nPractice Started")
    print("Student : Aravinthaa")
    print("Alphabet: A")

    # -----------------------------------------
    # CREATE PREDICTION
    # -----------------------------------------

    prediction = PredictionResult(

        gesture="A",

        confidence=0.98,

        model_version="1.0.0",

        inference_time_ms=5.2

    )

    # -----------------------------------------
    # PROCESS PREDICTION
    # -----------------------------------------

    workflow_result = (

        workflow.process_prediction(

            prediction

        )

    )

    print("\nPrediction Status")
    print("-" * 50)

    print(
        f"Status     : "
        f"{workflow_result['status']}"
    )

    print(
        f"Prediction : "
        f"{workflow_result['prediction']}"
    )

    print(
        f"Confidence : "
        f"{workflow_result['confidence']}"
    )

    # -----------------------------------------
    # SUBMIT ATTEMPT
    # -----------------------------------------

    result = (

        workflow.submit_attempt()

    )

    # -----------------------------------------
    # CHECK RESULT
    # -----------------------------------------

    if result["status"] == "NOT_READY":

        print("\nPrediction is not stable.")
        return

    if result["status"] == "ASSESSED":

        assessment = (

            result["assessment"]

        )

        print("\nAssessment Result")
        print("-" * 50)

        print(
            f"Expected : "
            f"{assessment['expected_gesture']}"
        )

        print(
            f"Predicted: "
            f"{assessment['predicted_gesture']}"
        )

        print(
            f"Result   : "
            f"{'✓ Correct' if assessment['correct'] else '✗ Incorrect'}"
        )

        print("\nSession Summary")
        print("-" * 50)

        print(
            result["session_summary"]
        )


if __name__ == "__main__":

    main()