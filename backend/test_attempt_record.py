from backend.app.ai.learning.attempt_record import (
    AttemptRecord
)


def main():

    attempt = AttemptRecord(

        student="Aravinthaa",

        expected_gesture="A",

        predicted_gesture="A",

        correct=True,

        confidence=0.98,

        inference_time_ms=5.2,

        model_version="1.0.0"

    )

    print("\nAttempt Record")

    print("-" * 50)

    print(attempt.to_dict())


if __name__ == "__main__":

    main()