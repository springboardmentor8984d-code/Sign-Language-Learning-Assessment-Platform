import json
import os


class ConfusionAnalysis:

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
    # BUILD CONFUSION MATRIX
    # --------------------------------------------------

    def get_confusion_matrix(

        self,

        student_name

    ):

        attempts = (

            self.load_attempts()

        )

        matrix = {}

        for attempt in attempts:

            if (

                attempt.get(

                    "student"

                )

                != student_name

            ):

                continue

            expected = (

                attempt.get(

                    "expected_gesture"

                )

            )

            predicted = (

                attempt.get(

                    "predicted_gesture"

                )

            )

            if expected not in matrix:

                matrix[expected] = {}

            if predicted not in matrix[expected]:

                matrix[expected][predicted] = 0

            matrix[expected][predicted] += 1

        return matrix

    # --------------------------------------------------
    # PRINT CONFUSION DETAILS
    # --------------------------------------------------

    def print_confusion(

        self,

        student_name

    ):

        matrix = (

            self.get_confusion_matrix(

                student_name

            )

        )

        for expected in sorted(

            matrix.keys()

        ):

            print()

            print(

                f"Expected: {expected}"

            )

            print(

                "-" * 40

            )

            predictions = matrix[

                expected

            ]

            sorted_predictions = sorted(

                predictions.items(),

                key=lambda item:

                item[1],

                reverse=True

            )

            for (

                predicted,

                count

            ) in sorted_predictions:

                print(

                    f"Predicted "

                    f"{predicted}: "

                    f"{count}"

                )