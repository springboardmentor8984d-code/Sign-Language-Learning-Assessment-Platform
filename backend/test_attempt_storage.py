import os

from backend.app.ai.learning.attempt_record import (
    AttemptRecord
)

from backend.app.ai.learning.attempt_storage import (
    AttemptStorage
)


def main():

    file_path = os.path.join(

        "backend",

        "app",

        "ai",

        "data",

        "practice_attempts.json"

    )

    storage = AttemptStorage(
        file_path
    )

    attempt = AttemptRecord(

        student="Aravinthaa",

        expected_gesture="A",

        predicted_gesture="A",

        correct=True,

        confidence=0.98,

        inference_time_ms=5.2,

        model_version="1.0.0"

    )

    storage.save_attempt(
        attempt
    )

    print("\nStored Attempts")

    print("-" * 50)

    attempts = storage.load_attempts()

    for item in attempts:

        print(item)


if __name__ == "__main__":

    main()