import os

from backend.app.ai.learning.alphabet_performance import (
    AlphabetPerformance
)


def main():

    file_path = os.path.join(

        "backend",

        "app",

        "ai",

        "data",

        "practice_attempts.json"

    )

    performance = AlphabetPerformance(

        file_path

    )

    results = (

        performance.get_performance(

            "Aravinthaa"

        )

    )

    print(

        "\nAlphabet Performance"

    )

    print(

        "=" * 70

    )

    for alphabet in sorted(

        results.keys()

    ):

        data = results[

            alphabet

        ]

        print(

            f"{alphabet} | "

            f"Attempts: "

            f"{data['attempts']} | "

            f"Correct: "

            f"{data['correct']} | "

            f"Incorrect: "

            f"{data['incorrect']} | "

            f"Accuracy: "

            f"{data['accuracy']}% | "

            f"Confidence: "

            f"{data['average_confidence']}"

        )

    weak_alphabets = (

        performance.get_weak_alphabets(

            "Aravinthaa"

        )

    )

    print(

        "\nWeak Alphabets"

    )

    print(

        "-" * 50

    )

    if weak_alphabets:

        print(

            ", ".join(

                sorted(

                    weak_alphabets

                )

            )

        )

    else:

        print(

            "No weak alphabets found."

        )


if __name__ == "__main__":

    main()