import os
import json

from backend.app.ai.analytics.progress_analyzer import (
    ProgressAnalyzer
)


def main():

    print("\n")
    print("=" * 60)
    print("DAY 10 - COMPLETE SYSTEM TEST")
    print("=" * 60)

    # --------------------------------------------------
    # PRACTICE ATTEMPTS FILE
    # --------------------------------------------------

    attempts_file = os.path.join(

        "backend",
        "app",
        "ai",
        "data",
        "practice_attempts.json"

    )

    # --------------------------------------------------
    # PROGRESS ANALYZER
    # --------------------------------------------------

    print("\n")
    print("1. Testing Progress Analyzer")
    print("-" * 60)

    analyzer = ProgressAnalyzer(

        attempts_file

    )

    report = analyzer.generate_report()

    print("\nProgress Analysis Successful")

    print(
        f"Total Attempts      : "
        f"{report['total_practice_attempts']}"
    )

    print(
        f"Accuracy            : "
        f"{report['accuracy_percent']}%"
    )

    print(
        f"Average Confidence  : "
        f"{report['average_confidence']}"
    )

    print(
        f"Practice Streak     : "
        f"{report['daily_practice_streak']} days"
    )

    # --------------------------------------------------
    # STRONGEST ALPHABETS
    # --------------------------------------------------

    print("\n")
    print("2. Strongest Alphabets")
    print("-" * 60)

    strongest = (

        report[

            "strongest_alphabets"

        ]

    )

    for alphabet, accuracy in (

        list(

            strongest.items()

        )

        [:5]

    ):

        print(

            f"{alphabet} : "
            f"{accuracy}%"

        )

    # --------------------------------------------------
    # WEAKEST ALPHABETS
    # --------------------------------------------------

    print("\n")
    print("3. Weakest Alphabets")
    print("-" * 60)

    weakest = (

        report[

            "weakest_alphabets"

        ]

    )

    for alphabet, accuracy in (

        weakest.items()

    ):

        print(

            f"{alphabet} : "
            f"{accuracy}%"

        )

    # --------------------------------------------------
    # MOST MISTAKEN ALPHABETS
    # --------------------------------------------------

    print("\n")
    print("4. Most Mistaken Alphabets")
    print("-" * 60)

    mistakes = (

        report[

            "most_mistaken_alphabets"

        ]

    )

    for alphabet, count in (

        list(

            mistakes.items()

        )

        [:5]

    ):

        print(

            f"{alphabet} : "
            f"{count} mistakes"

        )

    # --------------------------------------------------
    # RECENT HISTORY
    # --------------------------------------------------

    print("\n")
    print("5. Recent Practice History")
    print("-" * 60)

    recent_history = (

        report[

            "recent_practice_history"

        ]

    )

    for attempt in recent_history:

        print(

            f"{attempt['expected_gesture']} "
            f"-> "
            f"{attempt['predicted_gesture']} "
            f"| Correct: "
            f"{attempt['correct']}"

        )

    # --------------------------------------------------
    # SAVE COMPLETE REPORT
    # --------------------------------------------------

    report_path = os.path.join(

        "backend",
        "app",
        "ai",
        "data",
        "complete_progress_report.json"

    )

    with open(

        report_path,

        "w",

        encoding="utf-8"

    ) as file:

        json.dump(

            report,

            file,

            indent=4

        )

    print("\n")
    print("=" * 60)
    print("DAY 10 TEST COMPLETED SUCCESSFULLY")
    print("=" * 60)

    print(
        "\nReport Saved:"
    )

    print(

        report_path

    )


if __name__ == "__main__":

    main()