import cv2
import traceback

from backend.app.ai.engine.ai_engine import (
    AIEngine
)

from backend.app.ai.learning.practice_workflow import (
    PracticeWorkflow
)


def main():

    print("\nStarting Live Practice")
    print("-" * 50)

    # --------------------------------------------------
    # STUDENT
    # --------------------------------------------------

    student_name = "Aravinthaa"

    # --------------------------------------------------
    # ALPHABETS TO PRACTICE
    # --------------------------------------------------

    alphabets = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")

    current_index = 0

    expected_alphabet = alphabets[
        current_index
    ]

    # --------------------------------------------------
    # CREATE WORKFLOW
    # --------------------------------------------------

    workflow = PracticeWorkflow(
        student_name
    )

    workflow.start_practice(
        expected_alphabet
    )

    # --------------------------------------------------
    # LOAD AI ENGINE
    # --------------------------------------------------

    print("\nLoading AI Model...")
    print("-" * 50)

    engine = AIEngine()

    print("\nModel Loaded Successfully")

    print(
        "Model Version : "
        f"{engine.prediction_service.model_manager.get_model_version()}"
    )

    # --------------------------------------------------
    # START CAMERA
    # --------------------------------------------------

    camera = cv2.VideoCapture(0)

    if not camera.isOpened():

        print(
            "\nFailed to open webcam."
        )

        return

    print("\nWebcam Started")

    print(
        f"Show the sign: {expected_alphabet}"
    )

    print(
        "Hold the sign steady."
    )

    print(
        "Press SPACE to submit."
    )

    print(
        "Press Q to quit."
    )

    # --------------------------------------------------
    # DISPLAY STATE
    # --------------------------------------------------

    last_gesture = "Waiting..."

    last_confidence = 0.0

    last_result = "Waiting..."

    # --------------------------------------------------
    # LIVE LOOP
    # --------------------------------------------------

    while True:

        success, frame = camera.read()

        if not success:

            print(
                "\nFailed to capture frame."
            )

            break

        # --------------------------------------------------
        # MIRROR FRAME
        # --------------------------------------------------

        frame = cv2.flip(
            frame,
            1
        )

        # --------------------------------------------------
        # AI PREDICTION
        # --------------------------------------------------

        try:

            prediction_result = (

                engine.predict(

                    frame.copy()

                )

            )

            # --------------------------------------------------
            # PROCESS PREDICTION
            # --------------------------------------------------

            workflow_result = (

                workflow.process_prediction(

                    prediction_result

                )

            )

            status = (

                workflow_result[

                    "status"

                ]

            )

            # ==================================================
            # NO HAND
            # ==================================================

            if status == "NO_HAND":

                last_gesture = (
                    "NO HAND DETECTED"
                )

                last_confidence = 0.0

                last_result = (
                    "SHOW YOUR HAND"
                )

            # ==================================================
            # UNSTABLE
            # ==================================================

            elif status == "UNSTABLE":

                last_gesture = (
                    "STABILIZING..."
                )

                last_confidence = (

                    prediction_result.confidence

                )

                last_result = (
                    "HOLD STEADY"
                )

            # ==================================================
            # STABLE
            # ==================================================

            elif status == "STABLE":

                last_gesture = (

                    workflow_result[

                        "prediction"

                    ]

                )

                last_confidence = (

                    workflow_result[

                        "confidence"

                    ]

                )

                last_result = (
                    "READY - PRESS SPACE"
                )

        except Exception as error:

            print(
                f"\nPrediction Error: "
                f"{error}"
            )

            traceback.print_exc()

            last_gesture = (
                "ERROR"
            )

            last_confidence = 0.0

            last_result = (
                "ERROR"
            )

        # --------------------------------------------------
        # DISPLAY EXPECTED ALPHABET
        # --------------------------------------------------

        cv2.putText(

            frame,

            f"Expected: {expected_alphabet}",

            (20, 40),

            cv2.FONT_HERSHEY_SIMPLEX,

            1,

            (0, 255, 0),

            2

        )

        # --------------------------------------------------
        # DISPLAY PREDICTION
        # --------------------------------------------------

        cv2.putText(

            frame,

            f"Prediction: {last_gesture}",

            (20, 80),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.8,

            (255, 255, 255),

            2

        )

        # --------------------------------------------------
        # DISPLAY CONFIDENCE
        # --------------------------------------------------

        cv2.putText(

            frame,

            f"Confidence: "
            f"{last_confidence:.2f}",

            (20, 115),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.7,

            (255, 255, 255),

            2

        )

        # --------------------------------------------------
        # DISPLAY RESULT
        # --------------------------------------------------

        cv2.putText(

            frame,

            f"Result: {last_result}",

            (20, 150),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.8,

            (255, 255, 255),

            2

        )

        # --------------------------------------------------
        # DISPLAY PROGRESS
        # --------------------------------------------------

        cv2.putText(

            frame,

            f"Alphabet "
            f"{current_index + 1}"
            f"/"
            f"{len(alphabets)}",

            (20, 185),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.7,

            (255, 255, 255),

            2

        )

        # --------------------------------------------------
        # DISPLAY CONTROLS
        # --------------------------------------------------

        cv2.putText(

            frame,

            "SPACE = Submit | Q = Quit",

            (20, 225),

            cv2.FONT_HERSHEY_SIMPLEX,

            0.7,

            (255, 255, 255),

            2

        )

        # --------------------------------------------------
        # SHOW CAMERA
        # --------------------------------------------------

        cv2.imshow(

            "Live Sign Language Practice",

            frame

        )

        # --------------------------------------------------
        # READ KEY
        # --------------------------------------------------

        key = (

            cv2.waitKey(1)

            & 0xFF

        )

        # ==================================================
        # SUBMIT ATTEMPT
        # ==================================================

        if key == 32:

            print(
                "\nSubmitting Attempt..."
            )

            try:

                submit_result = (

                    workflow.submit_attempt()

                )

                status = (

                    submit_result[

                        "status"

                    ]

                )

                # --------------------------------------------------
                # NOT READY
                # --------------------------------------------------

                if status == "NOT_READY":

                    print(
                        "\nPrediction is not stable."
                    )

                    print(
                        "Hold the sign steady "
                        "before pressing SPACE."
                    )

                    last_result = (
                        "NOT READY"
                    )

                # --------------------------------------------------
                # ASSESSED
                # --------------------------------------------------

                elif status == "ASSESSED":

                    assessment = (

                        submit_result[

                            "assessment"

                        ]

                    )

                    print(
                        "\nAssessment Result"
                    )

                    print(
                        "-" * 50
                    )

                    print(
                        f"Expected  : "
                        f"{assessment['expected_gesture']}"
                    )

                    print(
                        f"Predicted : "
                        f"{assessment['predicted_gesture']}"
                    )

                    print(
                        f"Confidence: "
                        f"{assessment['confidence']:.4f}"
                    )

                    print(
                        f"Inference : "
                        f"{assessment['inference_time_ms']:.2f} ms"
                    )

                    if assessment["correct"]:

                        print(
                            "Result    : ✓ CORRECT"
                        )

                        last_result = (
                            "CORRECT"
                        )

                    else:

                        print(
                            "Result    : ✗ INCORRECT"
                        )

                        last_result = (
                            "INCORRECT"
                        )

                    last_gesture = (

                        assessment[

                            "predicted_gesture"

                        ]

                    )

                    last_confidence = (

                        assessment[

                            "confidence"

                        ]

                    )

                    # ==================================================
                    # MOVE TO NEXT ALPHABET
                    # ==================================================

                    current_index += 1

                    # --------------------------------------------------
                    # ALL ALPHABETS COMPLETED
                    # --------------------------------------------------

                    if current_index >= len(
                        alphabets
                    ):

                        print(
                            "\nAll alphabets completed."
                        )

                        break

                    # --------------------------------------------------
                    # NEXT ALPHABET
                    # --------------------------------------------------

                    expected_alphabet = (

                        alphabets[

                            current_index

                        ]

                    )

                    workflow.start_practice(

                        expected_alphabet

                    )

                    last_gesture = (
                        "Waiting..."
                    )

                    last_confidence = 0.0

                    last_result = (
                        "SHOW NEXT SIGN"
                    )

                    print(
                        "\nNext alphabet:"
                        f" {expected_alphabet}"
                    )

            except Exception as error:

                print(

                    f"\nSubmission Error: "
                    f"{error}"

                )

                traceback.print_exc()

                last_result = (
                    "SUBMISSION ERROR"
                )

        # ==================================================
        # QUIT
        # ==================================================

        if key == ord("q"):

            workflow.practice_session.end_practice()

            break

    # --------------------------------------------------
    # RELEASE CAMERA
    # --------------------------------------------------

    camera.release()

    cv2.destroyAllWindows()

    print(
        "\nLive Practice Ended"
    )


if __name__ == "__main__":

    main()