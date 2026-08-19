import json
import os


class PracticeHistory:

    def __init__(self, file_path):

        self.file_path = file_path

    # --------------------------------------------------
    # LOAD ATTEMPTS
    # --------------------------------------------------

    def load_attempts(self):

        if not os.path.exists(
            self.file_path
        ):

            return []

        with open(
            self.file_path,
            "r"
        ) as file:

            data = json.load(
                file
            )

        return data

    # --------------------------------------------------
    # GET STUDENT ATTEMPTS
    # --------------------------------------------------

    def get_student_attempts(
        self,
        student_name
    ):

        attempts = (

            self.load_attempts()

        )

        student_attempts = [

            attempt

            for attempt in attempts

            if attempt.get(
                "student"
            )
            == student_name

        ]

        return student_attempts

    # --------------------------------------------------
    # GET SUMMARY
    # --------------------------------------------------

    def get_summary(
        self,
        student_name
    ):

        attempts = (

            self.get_student_attempts(

                student_name

            )

        )

        if not attempts:

            return {

                "student": student_name,

                "total_attempts": 0,

                "correct": 0,

                "incorrect": 0,

                "accuracy": 0.0,

                "average_confidence": 0.0,

                "average_inference_time_ms": 0.0

            }

        total_attempts = (

            len(attempts)

        )

        correct = sum(

            1

            for attempt in attempts

            if attempt.get(
                "correct"
            )

        )

        incorrect = (

            total_attempts

            - correct

        )

        accuracy = (

            correct

            / total_attempts

            * 100

        )

        average_confidence = (

            sum(

                attempt.get(

                    "confidence",

                    0.0

                )

                for attempt in attempts

            )

            / total_attempts

        )

        average_inference_time = (

            sum(

                attempt.get(

                    "inference_time_ms",

                    0.0

                )

                for attempt in attempts

            )

            / total_attempts

        )

        return {

            "student": student_name,

            "total_attempts": total_attempts,

            "correct": correct,

            "incorrect": incorrect,

            "accuracy": round(

                accuracy,

                2

            ),

            "average_confidence": round(

                average_confidence,

                4

            ),

            "average_inference_time_ms": round(

                average_inference_time,

                2

            )

        }