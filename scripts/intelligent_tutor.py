import cv2
import time
import json
import random
import os
from realtime_pipeline import RealTimePipeline
from error_analysis import ErrorAnalyzer

class IntelligentTutor:
    def __init__(self):
        self.pipeline = RealTimePipeline(stabilization_frames=10)
        self.analyzer = ErrorAnalyzer()
        self.history_file = "assessment_history.json"
        
        if not os.path.exists(self.history_file):
            with open(self.history_file, 'w') as f:
                json.dump([], f)

    def _generate_contextual_feedback(self, expected, predicted, is_correct, insights):
        """Generates dynamic, actionable feedback based on historical patterns."""
        feedback = []
        
        if is_correct:
            trend = insights.get("performance_trends", {}).get(expected, "")
            if trend == "Declining":
                feedback.append(f"Great job! You broke your losing streak with '{expected}'.")
            else:
                feedback.append(f"Excellent! Perfect execution of '{expected}'.")
            return " ".join(feedback)

        # Handle Incorrect Signs contextually
        pair_key = f"{expected} -> {predicted}"
        confused_pairs = insights.get("frequently_confused_pairs", {})
        
        if pair_key in confused_pairs:
            feedback.append(f"Careful! You have confused '{expected}' with '{predicted}' {confused_pairs[pair_key]} times before.")
            feedback.append("Focus specifically on your thumb placement and finger separation.")
        else:
            feedback.append(f"AI stabilized on '{predicted}', but we needed '{expected}'.")
            
        if expected in insights.get("immediate_revision_required", []):
            feedback.append(f"Take your time. This is a priority revision letter for you.")
            
        return " ".join(feedback)

    def start_personalized_session(self, expected_gesture):
        """Runs the live practice session using historical awareness."""
        cap = cv2.VideoCapture(0)
        
        # 1. Pre-Session Insight Retrieval
        insights = self.analyzer.generate_insights()
        is_insightful = isinstance(insights, dict) and "status" not in insights
        
        print(f"\n--- 🧠 INTELLIGENT TUTOR SESSION ---")
        print(f"Target: {expected_gesture}")
        if is_insightful and expected_gesture in insights.get("immediate_revision_required", []):
            print(f"💡 AI Coach: I noticed you've been struggling with '{expected_gesture}'. Let's get it right this time!")
            
        is_complete = False
        
        while not is_complete:
            success, frame = cap.read()
            if not success: break
            frame = cv2.flip(frame, 1)
            
            # Run the Real-Time Pipeline
            state = self.pipeline.process_frame(frame)
            
            # HUD Display
            cv2.putText(frame, f"Practice: {expected_gesture}", (10, 40), cv2.FONT_HERSHEY_DUPLEX, 1, (255, 255, 255), 2)
            if state["raw_prediction"] and not state["stable_prediction"]:
                cv2.putText(frame, f"Stabilizing...", (10, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                
            cv2.imshow("Intelligent Tutor", frame)
            
            # 2. Post-Prediction Assessment & Update
            if state["stable_prediction"]:
                predicted = state["stable_prediction"]
                is_correct = (predicted == expected_gesture)
                
                # Generate Contextual Feedback
                personalized_feedback = self._generate_contextual_feedback(expected_gesture, predicted, is_correct, insights if is_insightful else {})
                
                # Save to Database
                with open(self.history_file, 'r') as f:
                    history = json.load(f)
                    
                record = {
                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "expected_gesture": expected_gesture,
                    "predicted_gesture": predicted,
                    "is_correct": is_correct,
                    "confidence_score": state["confidence"],
                    "ai_tutor_feedback": personalized_feedback
                }
                
                history.append(record)
                
                with open(self.history_file, 'w') as f:
                    json.dump(history, f, indent=4)
                    
                print(f"\n✅ Assessment Complete!")
                print(f"Your Sign: {predicted}")
                print(f"Tutor Feedback: {personalized_feedback}")
                is_complete = True
                
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
                
        cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    tutor = IntelligentTutor()
    alphabets = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    tutor.start_personalized_session(random.choice(alphabets))