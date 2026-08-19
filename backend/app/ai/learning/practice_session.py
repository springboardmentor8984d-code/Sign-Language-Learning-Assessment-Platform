class PracticeSession:

    def __init__(self, student_name):

        self.student_name = student_name

        self.current_alphabet = None

        self.attempt_count = 0

        self.correct_attempts = 0

        self.incorrect_attempts = 0

        self.is_active = False

    # ==================================================
    # START PRACTICE
    # ==================================================

    def start_practice(self, alphabet):

        alphabet = alphabet.upper()

        if (

            len(alphabet) != 1

            or not alphabet.isalpha()

        ):

            raise ValueError(

                "Please provide a valid alphabet from A-Z."

            )

        self.current_alphabet = alphabet

        self.attempt_count = 0

        self.correct_attempts = 0

        self.incorrect_attempts = 0

        self.is_active = True

        print("\nPractice Started")

        print(

            f"Student : "

            f"{self.student_name}"

        )

        print(

            f"Alphabet: "

            f"{self.current_alphabet}"

        )

    # ==================================================
    # RECORD ATTEMPT
    # ==================================================

    def record_attempt(self, is_correct):

        if not self.is_active:

            raise ValueError(

                "Practice session is not active."

            )

        self.attempt_count += 1

        if is_correct:

            self.correct_attempts += 1

        else:

            self.incorrect_attempts += 1

    # ==================================================
    # GET ACCURACY
    # ==================================================

    def get_accuracy(self):

        if self.attempt_count == 0:

            return 0.0

        return (

            self.correct_attempts

            / self.attempt_count

        ) * 100

    # ==================================================
    # GET SESSION SUMMARY
    # ==================================================

    def get_session_summary(self):

        return {

            "student": self.student_name,

            "current_alphabet": (

                self.current_alphabet

            ),

            "attempt_count": (

                self.attempt_count

            ),

            "correct_attempts": (

                self.correct_attempts

            ),

            "incorrect_attempts": (

                self.incorrect_attempts

            ),

            "accuracy_percent": round(

                self.get_accuracy(),

                2

            ),

            "is_active": self.is_active

        }

    # ==================================================
    # PRINT SUMMARY
    # ==================================================

    def print_summary(self):

        summary = (

            self.get_session_summary()

        )

        print("\n")

        print("=" * 50)

        print("PRACTICE SESSION SUMMARY")

        print("=" * 50)

        print(

            f"Student       : "

            f"{summary['student']}"

        )

        print(

            f"Alphabet      : "

            f"{summary['current_alphabet']}"

        )

        print(

            f"Total Attempts: "

            f"{summary['attempt_count']}"

        )

        print(

            f"Correct       : "

            f"{summary['correct_attempts']}"

        )

        print(

            f"Incorrect     : "

            f"{summary['incorrect_attempts']}"

        )

        print(

            f"Accuracy      : "

            f"{summary['accuracy_percent']}%"

        )

        print("=" * 50)

    # ==================================================
    # END PRACTICE
    # ==================================================

    def end_practice(self):

        if not self.is_active:

            return self.get_session_summary()

        self.is_active = False

        self.print_summary()

        return self.get_session_summary()