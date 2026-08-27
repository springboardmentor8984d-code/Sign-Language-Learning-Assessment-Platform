"""
RecommendationService -- computes a user-specific, ranked list of gestures
to practice next, using ONLY that user's real historical records from the
existing `attempts` table (practice mode) and `assessment_answers` table
(assessment mode). No two users ever get the same recommendations unless
their underlying performance data happens to be identical.

Recommendation Priority formula (mentor spec, weights configurable below,
must sum to 1.0):

    priority = ERROR_RATE_WEIGHT      * error_rate
             + LOW_CONFIDENCE_WEIGHT  * low_confidence_factor
             + INSTABILITY_WEIGHT     * instability_factor
             + LOW_PRACTICE_WEIGHT    * insufficient_practice_factor
             + RECENT_DECLINE_WEIGHT  * recent_decline_factor

Every factor is in [0, 1], derived from real records:
  - error_rate: fraction of attempts on this gesture that were wrong.
  - low_confidence_factor: 1 - average confidence on this gesture.
  - instability_factor: 1 - (average gesture_stability_score / 100),
    only counted for attempts that have a stability score (realtime-flow
    attempts); defaults to 0 (no penalty) if never measured.
  - insufficient_practice_factor: how far below a "well-practiced"
    attempt count this gesture is (more practice -> factor approaches 0).
  - recent_decline_factor: 1 if the most recent half of this gesture's
    attempts scored worse (lower accuracy) than the earlier half, else 0.

Gestures the user has NEVER attempted are still surfaced (as
"insufficient_practice") so the full alphabet is eventually covered, not
just gestures the user has already struggled with.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.assessment_entities import AssessmentAnswer, AssessmentAttempt
from app.models.attempt import Attempt

ALPHABET = [chr(c) for c in range(ord("A"), ord("Z") + 1)]

# Configurable weights -- must sum to 1.0 (enforced below). Change these to
# retune the algorithm without touching any scoring logic.
ERROR_RATE_WEIGHT = 0.40
LOW_CONFIDENCE_WEIGHT = 0.20
INSTABILITY_WEIGHT = 0.15
LOW_PRACTICE_WEIGHT = 0.15
RECENT_DECLINE_WEIGHT = 0.10

_WEIGHT_SUM = (
    ERROR_RATE_WEIGHT + LOW_CONFIDENCE_WEIGHT + INSTABILITY_WEIGHT + LOW_PRACTICE_WEIGHT + RECENT_DECLINE_WEIGHT
)
if abs(_WEIGHT_SUM - 1.0) > 1e-6:
    raise ValueError(f"Recommendation weights must sum to 1.0, got {_WEIGHT_SUM}")

# A gesture with at least this many attempts is considered "well practiced"
# (insufficient_practice_factor bottoms out at 0 at/above this count).
WELL_PRACTICED_ATTEMPT_COUNT = 8


@dataclass
class GestureStats:
    label: str
    attempts: int = 0
    correct: int = 0
    confidences: List[float] = None
    stability_scores: List[float] = None
    is_correct_sequence: List[bool] = None  # chronological, for decline detection

    def __post_init__(self):
        if self.confidences is None:
            self.confidences = []
        if self.stability_scores is None:
            self.stability_scores = []
        if self.is_correct_sequence is None:
            self.is_correct_sequence = []

    @property
    def accuracy(self) -> float:
        return (self.correct / self.attempts) if self.attempts else 0.0


class RecommendationService:
    def get_recommendations(
        self, db: Session, user_id: str, top_n: int = 5, include_untried: bool = True
    ) -> List[dict]:
        stats = self._collect_stats(db, user_id)

        scored: List[dict] = []
        for label in ALPHABET:
            gs = stats.get(label, GestureStats(label=label))
            if gs.attempts == 0 and not include_untried:
                continue

            error_rate = 1.0 - gs.accuracy if gs.attempts else 1.0
            low_confidence_factor = (
                1.0 - (sum(gs.confidences) / len(gs.confidences)) if gs.confidences else 0.5
            )
            instability_factor = (
                1.0 - (sum(gs.stability_scores) / len(gs.stability_scores) / 100.0)
                if gs.stability_scores
                else 0.0
            )
            insufficient_practice_factor = max(
                0.0, (WELL_PRACTICED_ATTEMPT_COUNT - gs.attempts) / WELL_PRACTICED_ATTEMPT_COUNT
            )
            recent_decline_factor = self._recent_decline_factor(gs.is_correct_sequence)

            priority = (
                ERROR_RATE_WEIGHT * error_rate
                + LOW_CONFIDENCE_WEIGHT * low_confidence_factor
                + INSTABILITY_WEIGHT * instability_factor
                + LOW_PRACTICE_WEIGHT * insufficient_practice_factor
                + RECENT_DECLINE_WEIGHT * recent_decline_factor
            )

            reason = self._primary_reason(
                attempts=gs.attempts,
                error_rate=error_rate,
                low_confidence_factor=low_confidence_factor,
                instability_factor=instability_factor,
                insufficient_practice_factor=insufficient_practice_factor,
                recent_decline_factor=recent_decline_factor,
            )

            scored.append(
                {
                    "label": label,
                    "priority_score": round(priority, 4),
                    "attempts": gs.attempts,
                    "accuracy": round(gs.accuracy * 100, 1) if gs.attempts else None,
                    "average_confidence": (
                        round(sum(gs.confidences) / len(gs.confidences) * 100, 1) if gs.confidences else None
                    ),
                    "reason": reason,
                }
            )

        scored.sort(key=lambda s: s["priority_score"], reverse=True)
        return scored[:top_n]

    # ------------------------------------------------------------------ #
    @staticmethod
    def _collect_stats(db: Session, user_id: str) -> Dict[str, GestureStats]:
        stats: Dict[str, GestureStats] = defaultdict(lambda: GestureStats(label=""))

        practice_rows: List[Attempt] = (
            db.query(Attempt).filter(Attempt.user_id == user_id).order_by(Attempt.created_at.asc()).all()
        )
        for row in practice_rows:
            gs = stats[row.expected_label]
            gs.label = row.expected_label
            gs.attempts += 1
            if row.is_correct:
                gs.correct += 1
            conf = row.stable_confidence if row.stable_confidence is not None else row.confidence
            if conf is not None:
                gs.confidences.append(conf)
            if row.gesture_stability_score is not None:
                gs.stability_scores.append(row.gesture_stability_score)
            gs.is_correct_sequence.append(row.is_correct)

        answer_rows: List[AssessmentAnswer] = (
            db.query(AssessmentAnswer)
            .join(AssessmentAttempt, AssessmentAnswer.attempt_id == AssessmentAttempt.id)
            .filter(AssessmentAttempt.user_id == user_id)
            .order_by(AssessmentAnswer.created_at.asc())
            .all()
        )
        for row in answer_rows:
            gs = stats[row.expected_gesture]
            gs.label = row.expected_gesture
            gs.attempts += 1
            if row.is_correct:
                gs.correct += 1
            if row.confidence is not None:
                gs.confidences.append(row.confidence)
            if row.stability_score is not None:
                gs.stability_scores.append(row.stability_score)
            gs.is_correct_sequence.append(row.is_correct)

        return dict(stats)

    @staticmethod
    def _recent_decline_factor(is_correct_sequence: List[bool]) -> float:
        if len(is_correct_sequence) < 4:
            return 0.0
        mid = len(is_correct_sequence) // 2
        earlier, recent = is_correct_sequence[:mid], is_correct_sequence[mid:]
        earlier_acc = sum(earlier) / len(earlier) if earlier else 0.0
        recent_acc = sum(recent) / len(recent) if recent else 0.0
        return 1.0 if recent_acc < earlier_acc else 0.0

    @staticmethod
    def _primary_reason(
        *,
        attempts: int,
        error_rate: float,
        low_confidence_factor: float,
        instability_factor: float,
        insufficient_practice_factor: float,
        recent_decline_factor: float,
    ) -> str:
        if attempts == 0:
            return "Not practiced yet"
        candidates = [
            (ERROR_RATE_WEIGHT * error_rate, "Frequently incorrect"),
            (LOW_CONFIDENCE_WEIGHT * low_confidence_factor, "Low confidence"),
            (INSTABILITY_WEIGHT * instability_factor, "Unstable hand shape"),
            (LOW_PRACTICE_WEIGHT * insufficient_practice_factor, "Needs more practice"),
            (RECENT_DECLINE_WEIGHT * recent_decline_factor, "Recent performance declining"),
        ]
        candidates.sort(key=lambda c: c[0], reverse=True)
        top_weighted_value, top_reason = candidates[0]
        if top_weighted_value <= 0:
            return "Keep it up"
        return top_reason
