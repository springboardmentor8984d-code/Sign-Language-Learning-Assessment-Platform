import json
import os
from collections import defaultdict

class ErrorAnalyzer:
    def __init__(self, history_file="assessment_history.json"):
        self.history_file = history_file
        
    def load_history(self):
        """Loads the student's historical assessment data."""
        if not os.path.exists(self.history_file):
            return []
        with open(self.history_file, 'r') as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return []

    def generate_insights(self):
        """Processes historical data to extract actionable learning insights."""
        history = self.load_history()
        if not history:
            return {"status": "error", "message": "No history available to analyze."}

        confused_pairs = defaultdict(int)
        confidence_by_letter = defaultdict(list)
        attempts_by_letter = defaultdict(list)

        # 1. Aggregate Data
        for record in history:
            expected = record.get("expected_gesture")
            predicted = record.get("predicted_gesture")
            is_correct = record.get("is_correct")
            conf = record.get("confidence_score", 0.0)

            if expected and predicted:
                confidence_by_letter[expected].append(conf)
                attempts_by_letter[expected].append(is_correct)
                
                if not is_correct:
                    pair = f"{expected} -> {predicted}"
                    confused_pairs[pair] += 1

        # 2. Identify Frequently Confused Pairs
        sorted_pairs = sorted(confused_pairs.items(), key=lambda x: x[1], reverse=True)[:3]
        
        # 3. Identify Consistently Low Confidence
        low_conf = []
        for letter, confs in confidence_by_letter.items():
            avg_conf = sum(confs) / len(confs)
            if avg_conf < 0.60:
                low_conf.append({"letter": letter, "avg_confidence": round(avg_conf, 2)})

        # 4. Identify Revision Needs & Performance Trends
        revision_needed = []
        trends = {}
        
        for letter, attempts in attempts_by_letter.items():
            acc = sum(attempts) / len(attempts)
            if acc < 0.50:
                revision_needed.append(letter)
            
            # Trend calculation (Compare first half of history vs second half)
            if len(attempts) >= 4:
                half = len(attempts) // 2
                first_half = sum(attempts[:half]) / half
                second_half = sum(attempts[half:]) / len(attempts[half:])
                if second_half > first_half:
                    trends[letter] = "Improving"
                elif second_half < first_half:
                    trends[letter] = "Declining"
                else:
                    trends[letter] = "Stable"
            else:
                trends[letter] = "Need more data"

        # 5. Output as Structured JSON
        insights = {
            "frequently_confused_pairs": dict(sorted_pairs),
            "low_confidence_alphabets": low_conf,
            "immediate_revision_required": revision_needed,
            "performance_trends": trends
        }
        return insights

# --- Quick Test ---
if __name__ == "__main__":
    analyzer = ErrorAnalyzer()
    print(json.dumps(analyzer.generate_insights(), indent=4))