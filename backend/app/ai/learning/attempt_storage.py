import json
import os


class AttemptStorage:

    def __init__(self, file_path):

        self.file_path = file_path

        self._ensure_file_exists()

    # --------------------------------------------------

    def _ensure_file_exists(self):

        directory = os.path.dirname(
            self.file_path
        )

        if directory:

            os.makedirs(
                directory,
                exist_ok=True
            )

        if not os.path.exists(
            self.file_path
        ):

            with open(
                self.file_path,
                "w",
                encoding="utf-8"
            ) as file:

                json.dump(
                    [],
                    file,
                    indent=4
                )

    # --------------------------------------------------

    def load_attempts(self):

        with open(
            self.file_path,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    # --------------------------------------------------

    def save_attempt(self, attempt):

        attempts = self.load_attempts()

        attempts.append(
            attempt.to_dict()
        )

        with open(
            self.file_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                attempts,
                file,
                indent=4
            )

        print(
            "\nAttempt Saved Successfully"
        )

        print(
            f"Total Attempts: {len(attempts)}"
        )