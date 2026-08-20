"""
Personalized Recommendation Engine.
Analyzes full historical learner attempt records, accuracy, confusion pairs,
and state transitions to generate priority-ranked practice recommendations.
Does NOT randomly select alphabets.
"""

from typing import Dict, List, Any
from backend.app.ai.learning.learner_state_manager import LearnerStateManager
from backend.app.ai.learning.confusion_analysis import ConfusionAnalysis


class RecommendationEngine:

    def __init__(self):
        self.state_manager = LearnerStateManager()

    def generate_recommendations(
        self,
        attempts: List[Dict[str, Any]],
        confusion_matrix: Dict[str, Dict[str, int]] = None,
        limit: int = 5
    ) -> Dict[str, Any]:
        """
        Generates deterministic, priority-ranked recommendations for practice.
        """
        states = self.state_manager.calculate_states(attempts)
        recommendations = []

        # ----------------------------------------------------
        # Priority 1: NEEDS_REVISION or low accuracy (<60%)
        # ----------------------------------------------------
        for alpha, info in states.items():
            if info["state"] == "NEEDS_REVISION" or (info["total_attempts"] >= 3 and info["accuracy"] < 60.0):
                # Check for confusion pair
                reason = "Low accuracy on recent practice — requires revision"
                if confusion_matrix and alpha in confusion_matrix:
                    confused_with = [
                        pred for pred, cnt in confusion_matrix[alpha].items()
                        if pred != alpha and cnt >= 2
                    ]
                    if confused_with:
                        reason = f"Frequent confusion with '{', '.join(confused_with)}'"

                recommendations.append({
                    "alphabet": alpha,
                    "priority": 1,
                    "reason": reason,
                    "accuracy": info["accuracy"],
                    "average_confidence": info["average_confidence"],
                    "state": info["state"]
                })

        # ----------------------------------------------------
        # Priority 2: NOT_ATTEMPTED alphabets (unexplored learning)
        # ----------------------------------------------------
        unattempted = [alpha for alpha, info in states.items() if info["state"] == "NOT_ATTEMPTED"]
        for alpha in unattempted[:3]:
            recommendations.append({
                "alphabet": alpha,
                "priority": 2,
                "reason": "New alphabet — not yet attempted",
                "accuracy": 0.0,
                "average_confidence": 0.0,
                "state": "NOT_ATTEMPTED"
            })

        # ----------------------------------------------------
        # Priority 3: LEARNING / IMPROVING (working towards mastery)
        # ----------------------------------------------------
        for alpha, info in states.items():
            if info["state"] in ["LEARNING", "IMPROVING"] and info["accuracy"] < 85.0:
                recommendations.append({
                    "alphabet": alpha,
                    "priority": 3,
                    "reason": f"Progressing toward mastery (Current Accuracy: {info['accuracy']}%)",
                    "accuracy": info["accuracy"],
                    "average_confidence": info["average_confidence"],
                    "state": info["state"]
                })

        # Sort by priority ascending, then by accuracy ascending
        sorted_recs = sorted(
            recommendations,
            key=lambda x: (x["priority"], x["accuracy"])
        )

        # Deduplicate while preserving order
        unique_recs = []
        seen = set()
        for r in sorted_recs:
            if r["alphabet"] not in seen:
                seen.add(r["alphabet"])
                unique_recs.append(r)

        top_recs = unique_recs[:limit]
        next_alphabet = top_recs[0]["alphabet"] if top_recs else "A"

        return {
            "next_recommended_alphabet": next_alphabet,
            "recommendations": top_recs,
            "total_mastered": sum(1 for s in states.values() if s["state"] == "MASTERED"),
            "total_needs_revision": sum(1 for s in states.values() if s["state"] == "NEEDS_REVISION")
        }
