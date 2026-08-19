import os
import json

from backend.app.ai.analytics.progress_analyzer import (
    ProgressAnalyzer
)


def main():

    attempts_file = os.path.join(

        "backend",

        "app",

        "ai",

        "data",

        "practice_attempts.json"

    )

    analyzer = ProgressAnalyzer(

        attempts_file

    )

    report = analyzer.generate_report()

    print("\nStudent Progress Report")

    print("-" * 50)

    print(

        json.dumps(

            report,

            indent=4

        )

    )


if __name__ == "__main__":

    main()