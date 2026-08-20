import os

from backend.app.ai.learning.alphabet_selector import (
    AlphabetSelector
)

from backend.app.ai.learning.practice_session import (
    PracticeSession
)

from backend.app.ai.learning.assessment_engine import (
    AssessmentEngine
)

from backend.app.ai.learning.attempt_record import (
    AttemptRecord
)

from backend.app.ai.learning.attempt_storage import (
    AttemptStorage
)

from backend.app.ai.engine.prediction_smoother import (
    PredictionSmoother
)


class PracticeWorkflow:

    def __init__(self, student_name):

        self.student_name = student_name

        self.alphabet_selector = AlphabetSelector()

        self.practice_session = PracticeSession(
            student_name
        )

        self.assessment_engine = AssessmentEngine()

        self.prediction_smoother = PredictionSmoother(
            window_size=5,
            confidence_threshold=0.70,
            stable_count=3
        )

        # Stable gesture
        self.current_stable_prediction = None

        # Actual AI prediction result
        self.current_prediction_result = None

        file_path = os.path.join(
            "backend",
            "app",
            "ai",
            "data",
            "practice_attempts.json"
        )

        self.attempt_storage = AttemptStorage(
            file_path
        )

    # --------------------------------------------------
    # START PRACTICE
    # --------------------------------------------------

    def start_practice(self, alphabet):

        selected_alphabet = (
            self.alphabet_selector.select(
                alphabet
            )
        )

        self.practice_session.start_practice(
            selected_alphabet
        )

        self.prediction_smoother.clear()

        self.current_stable_prediction = None

        self.current_prediction_result = None

        return selected_alphabet

    # --------------------------------------------------
    # PROCESS CONTINUOUS PREDICTION
    # --------------------------------------------------

    def process_prediction(self, prediction_result):

        # ----------------------------------------------
        # NO HAND DETECTED
        # ----------------------------------------------

        if (
            prediction_result.gesture
            == "NO HAND DETECTED"
        ):

            self.prediction_smoother.clear()

            self.current_stable_prediction = None

            self.current_prediction_result = None

            return {

                "status": "NO_HAND",

                "prediction": None,

                "confidence": 0.0

            }

        # ----------------------------------------------
        # ADD PREDICTION TO SMOOTHER
        # ----------------------------------------------

        self.prediction_smoother.add_prediction(

            prediction_result.gesture,

            prediction_result.confidence

        )

        # ----------------------------------------------
        # GET STABLE PREDICTION
        # ----------------------------------------------

        stable_prediction = (

            self.prediction_smoother
            .get_stable_prediction()

        )

        # ----------------------------------------------
        # UNSTABLE
        # ----------------------------------------------

        if stable_prediction == "UNKNOWN":

            self.current_stable_prediction = None

            self.current_prediction_result = None

            return {

                "status": "UNSTABLE",

                "prediction": None,

                "confidence": (

                    prediction_result.confidence

                )

            }

        # ----------------------------------------------
        # STABLE
        # ----------------------------------------------

        self.current_stable_prediction = (

            stable_prediction

        )

        # Store the actual AI prediction result
        self.current_prediction_result = (

            prediction_result

        )

        return {

            "status": "STABLE",

            "prediction": stable_prediction,

            "confidence": (

                prediction_result.confidence

            )

        }

    # --------------------------------------------------
    # SUBMIT ATTEMPT
    # --------------------------------------------------

    def submit_attempt(self):

        # ----------------------------------------------
        # CHECK STABLE PREDICTION
        # ----------------------------------------------

        if (

            not self.current_stable_prediction

            or not self.current_prediction_result

        ):

            return {

                "status": "NOT_READY",

                "assessment": None

            }

        # ----------------------------------------------
        # EXPECTED GESTURE
        # ----------------------------------------------

        expected_gesture = (

            self.alphabet_selector.get_current()

        )

        # ----------------------------------------------
        # USE ACTUAL AI PREDICTION RESULT
        # ----------------------------------------------

        prediction_result = (

            self.current_prediction_result

        )

        # ----------------------------------------------
        # ASSESSMENT
        # ----------------------------------------------

        assessment = (

            self.assessment_engine.evaluate(

                expected_gesture,

                prediction_result

            )

        )

        # ----------------------------------------------
        # RECORD SESSION ATTEMPT
        # ----------------------------------------------

        self.practice_session.record_attempt(

            assessment["correct"]

        )

        # ----------------------------------------------
        # CREATE ATTEMPT RECORD
        # ----------------------------------------------

        attempt = AttemptRecord(

            student=self.student_name,

            expected_gesture=(

                assessment[

                    "expected_gesture"

                ]

            ),

            predicted_gesture=(

                assessment[

                    "predicted_gesture"

                ]

            ),

            correct=(

                assessment[

                    "correct"

                ]

            ),

            confidence=(

                assessment[

                    "confidence"

                ]

            ),

            inference_time_ms=(

                assessment[

                    "inference_time_ms"

                ]

            ),

            model_version=(

                assessment[

                    "model_version"

                ]

            )

        )

        # ----------------------------------------------
        # SAVE ATTEMPT
        # ----------------------------------------------

        self.attempt_storage.save_attempt(

            attempt

        )

        # ----------------------------------------------
        # CLEAR PREDICTIONS AFTER ASSESSMENT
        # ----------------------------------------------

        self.prediction_smoother.clear()

        self.current_stable_prediction = None

        self.current_prediction_result = None

        # ----------------------------------------------
        # RETURN RESULT
        # ----------------------------------------------

        return {

            "status": "ASSESSED",

            "assessment": assessment,

            "session_summary": (

                self.practice_session

                .get_session_summary()

            )

        }