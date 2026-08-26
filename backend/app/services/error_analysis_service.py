from collections import defaultdict
from typing import List, Optional
from datetime import datetime

from app.services.progress_service import ProgressService, get_progress_service
from app.schemas.error_analysis import (
    ConfusedGesturePair,
    LowConfidenceAlphabet,
    RepeatedMistake,
    AlphabetPerformanceTrend,
    ErrorAnalysisInsight,
)


class ErrorAnalysisService:
    def __init__(self, progress_service: ProgressService):
        self._progress_service = progress_service

    def analyze_student_errors(self, student_id: str) -> ErrorAnalysisInsight:
        student_id = student_id.strip()
        # Retrieve all attempts, reverse them to be in chronological order (oldest first)
        attempts = list(reversed(self._progress_service.get_history(student_id, limit=None)))

        # 1. Most frequently confused gesture pairs (expected -> predicted)
        # Only check incorrect attempts where both expected and predicted are present and expected != predicted
        confusion_counts = defaultdict(int)
        for a in attempts:
            if not a["correct"]:
                expected = a["alphabet_practiced"]
                predicted = a.get("predicted_alphabet")
                if expected and predicted and expected.upper() != predicted.upper():
                    confusion_counts[(expected.upper(), predicted.upper())] += 1

        most_confused_pairs = sorted(
            [
                ConfusedGesturePair(expected=pair[0], predicted=pair[1], count=count)
                for pair, count in confusion_counts.items()
            ],
            key=lambda x: x.count,
            reverse=True,
        )[:5]

        # 2. Alphabets with consistently low confidence (average confidence <= 0.80)
        confidence_by_alphabet = defaultdict(list)
        for a in attempts:
            alphabet = a["alphabet_practiced"].upper()
            confidence_by_alphabet[alphabet].append(a["confidence"])

        low_confidence_list = []
        for alphabet, confidences in confidence_by_alphabet.items():
            if len(confidences) >= 3:
                avg_conf = sum(confidences) / len(confidences)
                if avg_conf < 0.80:
                    low_confidence_list.append(
                        LowConfidenceAlphabet(
                            alphabet=alphabet,
                            average_confidence=round(avg_conf, 4),
                            attempts=len(confidences),
                        )
                    )
        low_confidence_alphabets = sorted(low_confidence_list, key=lambda x: x.average_confidence)

        # 3. Repeated mistakes across multiple sessions
        # For each alphabet, gather the session IDs of incorrect attempts
        incorrect_sessions_by_alphabet = defaultdict(set)
        incorrect_counts_by_alphabet = defaultdict(int)
        for a in attempts:
            if not a["correct"]:
                alphabet = a["alphabet_practiced"].upper()
                session_id = a.get("session_id")
                if session_id:
                    incorrect_sessions_by_alphabet[alphabet].add(session_id)
                    incorrect_counts_by_alphabet[alphabet] += 1

        repeated_mistakes = []
        for alphabet, sessions in incorrect_sessions_by_alphabet.items():
            if len(sessions) >= 2:
                repeated_mistakes.append(
                    RepeatedMistake(
                        alphabet=alphabet,
                        mistake_count=incorrect_counts_by_alphabet[alphabet],
                        sessions=sorted(list(sessions)),
                    )
                )
        repeated_mistakes.sort(key=lambda x: x.mistake_count, reverse=True)

        # 4. Gestures requiring immediate revision
        # Rule: lifetime accuracy < 60% with >= 3 attempts, OR last 2 consecutive attempts incorrect
        revision_required_gestures = []
        # Group attempts by alphabet in chronological order
        attempts_by_alphabet = defaultdict(list)
        for a in attempts:
            alphabet = a["alphabet_practiced"].upper()
            attempts_by_alphabet[alphabet].append(a)

        for alphabet, letter_attempts in attempts_by_alphabet.items():
            # Check 1: Lifetime accuracy < 60% with >= 3 attempts
            correct_count = sum(1 for a in letter_attempts if a["correct"])
            total_attempts = len(letter_attempts)
            accuracy = correct_count / total_attempts if total_attempts > 0 else 1.0

            # Check 2: Last 2 consecutive attempts incorrect
            last_two_incorrect = False
            if len(letter_attempts) >= 2:
                last_two_incorrect = not letter_attempts[-1]["correct"] and not letter_attempts[-2]["correct"]

            if (total_attempts >= 3 and accuracy < 0.60) or last_two_incorrect:
                revision_required_gestures.append(alphabet)

        revision_required_gestures.sort()

        # 5. Improvement or decline in performance for each alphabet (requires >= 4 attempts)
        performance_trends = []
        for alphabet, letter_attempts in attempts_by_alphabet.items():
            if len(letter_attempts) >= 4:
                mid = len(letter_attempts) // 2
                earlier = letter_attempts[:mid]
                later = letter_attempts[mid:]

                earlier_accuracy = sum(1 for a in earlier if a["correct"]) / len(earlier)
                later_accuracy = sum(1 for a in later if a["correct"]) / len(later)

                if later_accuracy > earlier_accuracy:
                    trend = "improving"
                elif later_accuracy < earlier_accuracy:
                    trend = "declining"
                else:
                    trend = "stable"

                performance_trends.append(
                    AlphabetPerformanceTrend(
                        alphabet=alphabet,
                        trend=trend,
                        earlier_accuracy=round(100 * earlier_accuracy, 2),
                        later_accuracy=round(100 * later_accuracy, 2),
                    )
                )
        performance_trends.sort(key=lambda x: x.alphabet)

        return ErrorAnalysisInsight(
            student_id=student_id,
            most_confused_pairs=most_confused_pairs,
            low_confidence_alphabets=low_confidence_alphabets,
            repeated_mistakes=repeated_mistakes,
            revision_required_gestures=revision_required_gestures,
            performance_trends=performance_trends,
        )


_error_analysis_service: Optional[ErrorAnalysisService] = None


def get_error_analysis_service() -> ErrorAnalysisService:
    global _error_analysis_service
    if _error_analysis_service is None:
        _error_analysis_service = ErrorAnalysisService(get_progress_service())
    return _error_analysis_service
from datetime import datetime
from collections import defaultdict
from typing import List, Dict

class ErrorAnalysisService:

    def analyze(self, attempts: List[Dict]):
        if not attempts:
            return {
                "success": False,
                "message": "No attempts found",
                "data": None,
                "timestamp": datetime.now().isoformat()
            }

        confused_pairs = defaultdict(int)
        for a in attempts:
            if not a["is_correct"]:
                pair = f"{a['target_letter']} → {a['predicted_letter']}"
                confused_pairs[pair] += 1

        top_confused = sorted(
            confused_pairs.items(), key=lambda x: x[1], reverse=True
        )[:5]

        letter_confidence = defaultdict(list)
        for a in attempts:
            letter_confidence[a["target_letter"]].append(a["confidence"])

        avg_confidence_per_letter = {
            letter: round(sum(confs) / len(confs), 4)
            for letter, confs in letter_confidence.items()
        }
        low_confidence = {
            k: v for k, v in avg_confidence_per_letter.items()
            if v < 0.7
        }

        mistake_counts = defaultdict(int)
        for a in attempts:
            if not a["is_correct"]:
                mistake_counts[a["target_letter"]] += 1

        repeated_mistakes = {
            k: v for k, v in mistake_counts.items()
            if v >= 2
        }

        letter_attempts = defaultdict(list)
        for a in attempts:
            letter_attempts[a["target_letter"]].append(a["is_correct"])

        letter_accuracy = {}
        for letter, results in letter_attempts.items():
            accuracy = round(sum(results) / len(results) * 100, 2)
            letter_accuracy[letter] = accuracy

        needs_revision = {
            k: v for k, v in letter_accuracy.items()
            if v < 60
        }

        improvement_trend = {}
        for letter, results in letter_attempts.items():
            if len(results) >= 4:
                first_half = results[:len(results)//2]
                second_half = results[len(results)//2:]
                first_acc = sum(first_half) / len(first_half)
                second_acc = sum(second_half) / len(second_half)
                diff = round((second_acc - first_acc) * 100, 2)
                if diff > 5:
                    trend = "improving"
                elif diff < -5:
                    trend = "declining"
                else:
                    trend = "stable"
                improvement_trend[letter] = {
                    "trend": trend,
                    "change_percent": diff
                }

        return {
            "success": True,
            "message": "Error analysis complete",
            "data": {
                "top_confused_pairs": [
                    {"pair": p, "count": c} for p, c in top_confused
                ],
                "low_confidence_alphabets": low_confidence,
                "repeated_mistakes": repeated_mistakes,
                "needs_immediate_revision": needs_revision,
                "improvement_trends": improvement_trend,
                "letter_accuracy": letter_accuracy,
                "generated_at": datetime.now().isoformat()
            },
            "timestamp": datetime.now().isoformat()
        }
