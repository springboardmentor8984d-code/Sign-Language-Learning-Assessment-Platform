import os

from backend.app.ai.learning.practice_history import (
    PracticeHistory
)


def main():

    file_path = os.path.join(

        "backend",

        "app",

        "ai",

        "data",

        "practice_attempts.json"

    )

    history = PracticeHistory(

        file_path

    )

    summary = (

        history.get_summary(

            "Aravinthaa"

        )

    )

    print(

        "\nPractice History Summary"

    )

    print(

        "-" * 50

    )

    print(

        f"Student              : "

        f"{summary['student']}"

    )

    print(

        f"Total Attempts       : "

        f"{summary['total_attempts']}"

    )

    print(

        f"Correct              : "

        f"{summary['correct']}"

    )

    print(

        f"Incorrect            : "

        f"{summary['incorrect']}"

    )

    print(

        f"Accuracy             : "

        f"{summary['accuracy']}%"

    )

    print(

        f"Average Confidence   : "

        f"{summary['average_confidence']}"

    )

    print(

        f"Average Inference   : "

        f"{summary['average_inference_time_ms']} ms"

    )


if __name__ == "__main__":

    main()