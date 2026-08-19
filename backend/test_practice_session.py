from backend.app.ai.learning.practice_session import PracticeSession


def main():

    session = PracticeSession(
        "Aravinthaa"
    )

    session.start_practice("A")

    session.record_attempt(True)

    session.record_attempt(True)

    session.record_attempt(False)

    print("\nSession Summary")
    print("-" * 50)

    print(
        session.get_session_summary()
    )


if __name__ == "__main__":

    main()