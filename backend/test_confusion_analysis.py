import os

from backend.app.ai.learning.confusion_analysis import (
    ConfusionAnalysis
)


def main():

    file_path = os.path.join(

        "backend",

        "app",

        "ai",

        "data",

        "practice_attempts.json"

    )

    analysis = ConfusionAnalysis(

        file_path

    )

    print(

        "\nConfusion Analysis"

    )

    print(

        "=" * 60

    )

    analysis.print_confusion(

        "Aravinthaa"

    )


if __name__ == "__main__":

    main()