import json
import os

from collections import Counter, defaultdict
from datetime import datetime, timedelta


class ProgressAnalyzer:

    def __init__(self, attempts_file):

        self.attempts_file = attempts_file

    # --------------------------------------------------
    # LOAD ATTEMPTS
    # --------------------------------------------------

    def load_attempts(self):

        if not os.path.exists(
            self.attempts_file
        ):

            return []

        with open(
            self.attempts_file,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    # --------------------------------------------------
    # CALCULATE ACCURACY
    # --------------------------------------------------

    def calculate_accuracy(
        self,
        attempts
    ):

        if not attempts:

            return 0.0

        correct_attempts = sum(

            1

            for attempt in attempts

            if attempt.get(
                "correct",
                False
            )

        )

        return round(

            (

                correct_attempts

                /

                len(attempts)

            ) * 100,

            2

        )

    # --------------------------------------------------
    # MOST MISTAKEN ALPHABETS
    # --------------------------------------------------

    def get_most_mistaken_alphabets(
        self,
        attempts
    ):

        incorrect_attempts = [

            attempt.get(
                "expected_gesture"
            )

            for attempt in attempts

            if not attempt.get(
                "correct",
                False
            )

        ]

        return dict(

            Counter(

                incorrect_attempts

            ).most_common()

        )

    # --------------------------------------------------
    # ALPHABET ACCURACY
    # --------------------------------------------------

    def get_strongest_alphabets(
        self,
        attempts
    ):

        alphabet_stats = defaultdict(

            lambda: {

                "correct": 0,

                "total": 0

            }

        )

        for attempt in attempts:

            alphabet = attempt.get(

                "expected_gesture"

            )

            alphabet_stats[

                alphabet

            ][

                "total"

            ] += 1

            if attempt.get(

                "correct",

                False

            ):

                alphabet_stats[

                    alphabet

                ][

                    "correct"

                ] += 1

        results = {}

        for alphabet, stats in (

            alphabet_stats.items()

        ):

            accuracy = (

                stats["correct"]

                /

                stats["total"]

            ) * 100

            results[alphabet] = round(

                accuracy,

                2

            )

        return dict(

            sorted(

                results.items(),

                key=lambda item: item[1],

                reverse=True

            )

        )

    # --------------------------------------------------
    # WEAKEST ALPHABETS
    # --------------------------------------------------

    def get_weakest_alphabets(
        self,
        attempts,
        limit=5
    ):

        strongest = (

            self.get_strongest_alphabets(

                attempts

            )

        )

        weakest = dict(

            sorted(

                strongest.items(),

                key=lambda item: item[1]

            )

            [

                :limit

            ]

        )

        return weakest

    # --------------------------------------------------
    # AVERAGE CONFIDENCE
    # --------------------------------------------------

    def get_average_confidence(
        self,
        attempts
    ):

        if not attempts:

            return 0.0

        total_confidence = sum(

            attempt.get(

                "confidence",

                0.0

            )

            for attempt in attempts

        )

        return round(

            total_confidence

            /

            len(attempts),

            4

        )

    # --------------------------------------------------
    # DAILY PRACTICE STREAK
    # --------------------------------------------------

    def get_daily_practice_streak(
        self,
        attempts
    ):

        if not attempts:

            return 0

        practice_dates = set()

        for attempt in attempts:

            timestamp = attempt.get(

                "timestamp"

            )

            if not timestamp:

                continue

            try:

                date = (

                    datetime.fromisoformat(

                        timestamp

                    ).date()

                )

                practice_dates.add(

                    date

                )

            except ValueError:

                continue

        today = datetime.now().date()

        streak = 0

        current_date = today

        while current_date in (

            practice_dates

        ):

            streak += 1

            current_date -= timedelta(

                days=1

            )

        return streak

    # --------------------------------------------------
    # RECENT PRACTICE HISTORY
    # --------------------------------------------------

    def get_recent_history(
        self,
        attempts,
        limit=10
    ):

        return attempts[-limit:]

    # --------------------------------------------------
    # GENERATE REPORT
    # --------------------------------------------------

    def generate_report(self):

        attempts = self.load_attempts()

        if not attempts:

            return {

                "total_practice_attempts": 0,

                "accuracy_percent": 0.0,

                "most_mistaken_alphabets": {},

                "strongest_alphabets": {},

                "weakest_alphabets": {},

                "daily_practice_streak": 0,

                "average_confidence": 0.0,

                "recent_practice_history": []

            }

        return {

            "total_practice_attempts": len(

                attempts

            ),

            "accuracy_percent": (

                self.calculate_accuracy(

                    attempts

                )

            ),

            "most_mistaken_alphabets": (

                self.get_most_mistaken_alphabets(

                    attempts

                )

            ),

            "strongest_alphabets": (

                self.get_strongest_alphabets(

                    attempts

                )

            ),

            "weakest_alphabets": (

                self.get_weakest_alphabets(

                    attempts,

                    limit=5

                )

            ),

            "daily_practice_streak": (

                self.get_daily_practice_streak(

                    attempts

                )

            ),

            "average_confidence": (

                self.get_average_confidence(

                    attempts

                )

            ),

            "recent_practice_history": (

                self.get_recent_history(

                    attempts

                )

            )

        }