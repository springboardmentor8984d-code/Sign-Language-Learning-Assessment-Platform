import json
import os


class AlphabetPerformance:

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

            return json.load(
                file
            )

    # --------------------------------------------------
    # GET ALPHABET PERFORMANCE
    # --------------------------------------------------

    def get_performance(
        self,
        student_name
    ):

        attempts = self.load_attempts()

        student_attempts = [

            attempt

            for attempt in attempts

            if attempt.get(
                "student"
            )
            == student_name

        ]

        performance = {}

        for attempt in student_attempts:

            alphabet = (

                attempt.get(
                    "expected_gesture"
                )

            )

            if alphabet not in performance:

                performance[alphabet] = {

                    "attempts": 0,

                    "correct": 0,

                    "incorrect": 0,

                    "confidence_total": 0.0,

                    "inference_time_total": 0.0

                }

            performance[alphabet][
                "attempts"
            ] += 1

            if attempt.get(
                "correct"
            ):

                performance[alphabet][
                    "correct"
                ] += 1

            else:

                performance[alphabet][
                    "incorrect"
                ] += 1

            performance[alphabet][
                "confidence_total"
            ] += attempt.get(

                "confidence",

                0.0

            )

            performance[alphabet][
                "inference_time_total"
            ] += attempt.get(

                "inference_time_ms",

                0.0

            )

        # --------------------------------------------------
        # CALCULATE FINAL METRICS
        # --------------------------------------------------

        for alphabet in performance:

            data = performance[alphabet]

            attempts_count = (

                data["attempts"]

            )

            data["accuracy"] = round(

                (

                    data["correct"]

                    / attempts_count

                    * 100

                ),

                2

            )

            data["average_confidence"] = round(

                (

                    data["confidence_total"]

                    / attempts_count

                ),

                4

            )

            data[
                "average_inference_time_ms"
            ] = round(

                (

                    data[
                        "inference_time_total"
                    ]

                    / attempts_count

                ),

                2

            )

            del data[
                "confidence_total"
            ]

            del data[
                "inference_time_total"
            ]

        return performance

    # --------------------------------------------------
    # GET WEAK ALPHABETS
    # --------------------------------------------------

    def get_weak_alphabets(

        self,

        student_name,

        threshold=70.0

    ):

        performance = (

            self.get_performance(

                student_name

            )

        )

        weak_alphabets = [

            alphabet

            for alphabet, data

            in performance.items()

            if data["accuracy"]

            < threshold

        ]

        return weak_alphabets