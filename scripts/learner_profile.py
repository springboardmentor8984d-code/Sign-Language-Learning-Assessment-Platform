import json
import os
from datetime import datetime

class LearnerProfile:
    def __init__(self, profile_file="learner_profile.json"):
        self.profile_file = profile_file
        self.profile = self._load_profile()

    def _load_profile(self):
        """Loads the profile or creates a fresh one."""
        if os.path.exists(self.profile_file):
            try:
                with open(self.profile_file, 'r') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                pass
        
        return {
            "total_practice_sessions": 0,
            "total_attempts": 0,
            "alphabet_stats": {}
        }

    def _save_profile(self):
        """Saves the state continuously."""
        with open(self.profile_file, 'w') as f:
            json.dump(self.profile, f, indent=4)

    def session_start(self):
        self.profile["total_practice_sessions"] += 1
        self._save_profile()

    def update_profile(self, expected, is_correct, confidence):
        """Updates the exact mastery metrics required by the SRS."""
        self.profile["total_attempts"] += 1
        
        if expected not in self.profile["alphabet_stats"]:
            self.profile["alphabet_stats"][expected] = {
                "attempts": 0,
                "correct": 0,
                "consecutive_correct": 0,
                "consecutive_incorrect": 0,
                "avg_confidence": 0.0,
                "last_practiced": None
            }
            
        stats = self.profile["alphabet_stats"][expected]
        stats["attempts"] += 1
        
        # Calculate moving average for confidence
        prev_total = stats["avg_confidence"] * (stats["attempts"] - 1)
        stats["avg_confidence"] = round((prev_total + confidence) / stats["attempts"], 4)
        
        # Timestamp
        stats["last_practiced"] = datetime.now().isoformat()
        
        if is_correct:
            stats["correct"] += 1
            stats["consecutive_correct"] += 1
            stats["consecutive_incorrect"] = 0
        else:
            stats["consecutive_incorrect"] += 1
            stats["consecutive_correct"] = 0
            
        self._save_profile()

    def generate_practice_queue(self, error_insights):
        """
        Replaces random generation. 
        Calculates a prioritized practice queue with clear logical rationales.
        """
        queue = []
        alphabets = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        
        # 1. Highest Priority: Immediate Revision from Error Analysis
        for letter in error_insights.get("immediate_revision_required", []):
            queue.append({"letter": letter, "reason": "High error rate. Immediate revision required."})
            
        # 2. Priority: Frequently Confused Pairs
        confused = error_insights.get("frequently_confused_pairs", {})
        for pair, count in confused.items():
            target = pair.split(" -> ")[0]
            if not any(q['letter'] == target for q in queue):
                queue.append({"letter": target, "reason": f"Frequently confused with '{pair.split(' -> ')[1]}'."})
        
        # 3. Priority: Low Mastery or Low Confidence
        for letter, stats in self.profile["alphabet_stats"].items():
            mastery = stats["correct"] / stats["attempts"] if stats["attempts"] > 0 else 0
            
            if mastery < 0.6 and not any(q['letter'] == letter for q in queue):
                queue.append({"letter": letter, "reason": "Low overall mastery level."})
            elif stats["avg_confidence"] < 0.7 and stats["correct"] > 0 and not any(q['letter'] == letter for q in queue):
                 queue.append({"letter": letter, "reason": "Correct, but AI confidence remains low."})

        # 4. Priority: Unpracticed Letters (Fill the rest of the queue)
        unpracticed = [a for a in alphabets if a not in self.profile["alphabet_stats"]]
        for letter in unpracticed:
            if len(queue) >= 5: break
            queue.append({"letter": letter, "reason": "Not practiced recently."})
            
        return queue[:5] # Return top 5 dynamic recommendations