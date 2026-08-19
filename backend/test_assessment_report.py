import os

from backend.app.ai.assessment.assessment_report import (

    AssessmentReport

)


def main():

    student_name = "Aravinthaa"

    # --------------------------------------------------
    # PROJECT ROOT
    # --------------------------------------------------

    project_root = os.path.abspath(

        os.path.join(

            os.path.dirname(__file__),

            ".."

        )

    )

    # --------------------------------------------------
    # ATTEMPT FILE
    # --------------------------------------------------

    attempts_file_path = os.path.join(

        project_root,

        "backend",

        "app",

        "ai",

        "data",

        "practice_attempts.json"

    )

    # --------------------------------------------------
    # GENERATE REPORT
    # --------------------------------------------------

    report_generator = AssessmentReport(

        attempts_file_path

    )

    report = report_generator.generate(

        student_name

    )

    # --------------------------------------------------
    # DISPLAY REPORT
    # --------------------------------------------------

    print(

        "\nAssessment Report"

    )

    print(

        "=" * 60

    )

    print(

        f"Student          : "

        f"{report['student']}"

    )

    print(

        f"Total Attempts   : "

        f"{report['total_attempts']}"

    )

    print(

        f"Correct          : "

        f"{report['correct']}"

    )

    print(

        f"Incorrect        : "

        f"{report['incorrect']}"

    )

    print(

        f"Accuracy         : "

        f"{report['accuracy']}%"

    )

    print(

        f"Avg Confidence   : "

        f"{report['average_confidence']}"

    )

    print(

        f"Avg Inference    : "

        f"{report['average_inference_time_ms']} ms"

    )

    print(

        "\nAlphabet Performance"

    )

    print(

        "-" * 60

    )

    for alphabet, data in (

        report[

            "alphabet_performance"

        ].items()

    ):

        print(

            f"{alphabet} | "

            f"Attempts: "

            f"{data['attempts']} | "

            f"Correct: "

            f"{data['correct']} | "

            f"Incorrect: "

            f"{data['incorrect']} | "

            f"Accuracy: "

            f"{data['accuracy']}%"

        )

    print(

        "\nWeak Alphabets"

    )

    print(

        "-" * 60

    )

    if report[

        "weak_alphabets"

    ]:

        print(

            ", ".join(

                report[

                    "weak_alphabets"

                ]

            )

        )

    else:

        print(

            "No weak alphabets"

        )


if __name__ == "__main__":

    main()