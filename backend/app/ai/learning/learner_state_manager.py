"""
Learner State Manager.
Calculates alphabet-level mastery states and state transitions based on stored historical attempts.
Possible States:
- NOT_ATTEMPTED
- LEARNING
- IMPROVING
- MASTERED
- NEEDS_REVISION
"""

from datetime import datetime, timedelta
from typing import Dict, List, Any


class LearnerStateManager:

    VALID_STATES = {
        "NOT_ATTEMPTED",
        "LEARNING",
        "IMPROVING",
        "MASTERED",
        "NEEDS_REVISION"
    }

    def calculate_states(self, attempts: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        """
        Calculates state for each alphabet A-Z based on actual stored attempt history.
        """
        all_alphabets = [chr(i) for i in range(ord('A'), ord('Z') + 1)]
        stats = {
            alpha: {
                "attempts": 0,
                "correct": 0,
                "confidence_sum": 0.0,
                "last_timestamp": None
            }
            for alpha in all_alphabets
        }

        for attempt in attempts:
            expected = attempt.get("expected_gesture", "").strip().upper()
            if expected in stats:
                stats[expected]["attempts"] += 1
                if attempt.get("correct") is True:
                    stats[expected]["correct"] += 1
                stats[expected]["confidence_sum"] += attempt.get("confidence", 0.0)

                ts = attempt.get("timestamp")
                if ts:
                    try:
                        dt = datetime.fromisoformat(ts)
                        if stats[expected]["last_timestamp"] is None or dt > stats[expected]["last_timestamp"]:
                            stats[expected]["last_timestamp"] = dt
                    except ValueError:
                        pass

        now = datetime.now()
        states = {}

        for alpha in all_alphabets:
            data = stats[alpha]
            count = data["attempts"]

            if count == 0:
                state = "NOT_ATTEMPTED"
                acc = 0.0
                avg_conf = 0.0
            else:
                acc = round((data["correct"] / count) * 100.0, 2)
                avg_conf = round(data["confidence_sum"] / count, 4)

                is_stale = False
                if data["last_timestamp"] and (now - data["last_timestamp"]) > timedelta(days=7):
                    is_stale = True

                if is_stale and count >= 3 and acc < 85.0:
                    state = "NEEDS_REVISION"
                elif acc >= 85.0 and avg_conf >= 0.75 and count >= 3:
                    state = "MASTERED"
                elif acc >= 60.0 and count >= 3:
                    state = "IMPROVING"
                elif acc < 60.0 and count >= 3:
                    state = "NEEDS_REVISION"
                else:
                    state = "LEARNING"

            states[alpha] = {
                "state": state,
                "total_attempts": count,
                "accuracy": acc,
                "average_confidence": avg_conf,
                "last_practiced": data["last_timestamp"].isoformat() if data["last_timestamp"] else None
            }

        return states
