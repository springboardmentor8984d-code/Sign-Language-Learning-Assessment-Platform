import json
import os


class AssessmentReport:

    def __init__(self, attempts_file_path):

        self.attempts_file_path = (
            attempts_file_path
        )

        project_root = os.path.abspath(

            os.path.join(

                os.path.dirname(__file__),

                "../../../../"

            )

        )

        self.report_path = os.path.join(

            project_root,

            "backend",

            "app",

            "ai",

            "data",

            "assessment_report.json"

        )

    # --------------------------------------------------
    # LOAD ATTEMPTS
    # --------------------------------------------------

    def load_attempts(self):

        if not os.path.exists(

            self.attempts_file_path

        ):

            return []

        with open(

            self.attempts_file_path,

            "r",

            encoding="utf-8"

        ) as file:

            return json.load(file)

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

        return [

            attempt

            for attempt in attempts

            if attempt.get(

                "student"

            )

            == student_name

        ]

    # --------------------------------------------------
    # GENERATE REPORT
    # --------------------------------------------------

    def generate(

        self,

        student_name

    ):

        attempts = (

            self.get_student_attempts(

                student_name

            )

        )

        # ----------------------------------------------
        # NO ATTEMPTS
        # ----------------------------------------------

        if not attempts:

            report = {

                "student": student_name,

                "total_attempts": 0,

                "correct": 0,

                "incorrect": 0,

                "accuracy": 0.0,

                "average_confidence": 0.0,

                "average_inference_time_ms": 0.0,

                "alphabet_performance": {},

                "weak_alphabets": []

            }

        else:

            # ------------------------------------------
            # BASIC SUMMARY
            # ------------------------------------------

            total_attempts = (

                len(attempts)

            )

            correct = sum(

                1

                for attempt in attempts

                if attempt.get(

                    "correct",

                    False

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

            average_inference = (

                sum(

                    attempt.get(

                        "inference_time_ms",

                        0.0

                    )

                    for attempt in attempts

                )

                / total_attempts

            )

            # ------------------------------------------
            # ALPHABET PERFORMANCE
            # ------------------------------------------

            alphabet_data = {}

            for attempt in attempts:

                expected = (

                    attempt.get(

                        "expected_gesture"

                    )

                )

                if expected not in alphabet_data:

                    alphabet_data[

                        expected

                    ] = {

                        "attempts": 0,

                        "correct": 0,

                        "incorrect": 0

                    }

                alphabet_data[

                    expected

                ][

                    "attempts"

                ] += 1

                if attempt.get(

                    "correct",

                    False

                ):

                    alphabet_data[

                        expected

                    ][

                        "correct"

                    ] += 1

                else:

                    alphabet_data[

                        expected

                    ][

                        "incorrect"

                    ] += 1

            # ------------------------------------------
            # CALCULATE ALPHABET ACCURACY
            # ------------------------------------------

            weak_alphabets = []

            for alphabet, data in (

                alphabet_data.items()

            ):

                data[

                    "accuracy"

                ] = round(

                    data["correct"]

                    / data["attempts"]

                    * 100,

                    2

                )

                if data[

                    "accuracy"

                ] < 70:

                    weak_alphabets.append(

                        alphabet

                    )

            # ------------------------------------------
            # FINAL REPORT
            # ------------------------------------------

            report = {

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

                    average_inference,

                    2

                ),

                "alphabet_performance": alphabet_data,

                "weak_alphabets": sorted(

                    weak_alphabets

                )

            }

        # ----------------------------------------------
        # SAVE REPORT
        # ----------------------------------------------

        os.makedirs(

            os.path.dirname(

                self.report_path

            ),

            exist_ok=True

        )

        with open(

            self.report_path,

            "w",

            encoding="utf-8"

        ) as file:

            json.dump(

                report,

                file,

                indent=4

            )

        print(

            "\nAssessment Report Generated"

        )

        print(

            self.report_path

        )

        return report