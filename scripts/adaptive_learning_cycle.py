import cv2
import time
import json
import os
from realtime_pipeline import RealTimePipeline
from error_analysis import ErrorAnalyzer
from learner_profile import LearnerProfile

class AdaptiveLearningCycle:
    def __init__(self):
        print("Booting EdTech Adaptive Engine...")
        self.pipeline = RealTimePipeline(stabilization_frames=12)
        self.analyzer = ErrorAnalyzer()
        self.profile = LearnerProfile()
        self.history_file = "assessment_history.json"

    def _render_dashboard(self, recommendations, latest_feedback):
        """Displays the updated terminal dashboard between attempts."""
        print("\n" + "="*65)
        print(" 🎓 INTELLIGENT LEARNER DASHBOARD 🎓")
        print("="*65)
        print(f"Total Sessions : {self.profile.profile['total_practice_sessions']}")
        print(f"Total Attempts : {self.profile.profile['total_attempts']}")
        
        if latest_feedback:
            print("\n💬 LATEST FEEDBACK:")
            print(f"   {latest_feedback}")
            
        print("\n🎯 NEXT RECOMMENDED QUEUE:")
        for idx, rec in enumerate(recommendations, 1):
            print(f"   {idx}. Letter '{rec['letter']}' - Reason: {rec['reason']}")
        print("="*65 + "\n")
        time.sleep(2) # Give the user a moment to read the dashboard

    def start_cycle(self):
        self.profile.session_start()
        cap = cv2.VideoCapture(0)
        
        while True:
            # 1. Update Analytics & Generate New Recommendations
            insights = self.analyzer.generate_insights()
            recommendations = self.profile.generate_practice_queue(insights)
            
            if not recommendations:
                print("Incredible! You have mastered all letters.")
                break
                
            # Pop the highest priority recommendation
            current_target = recommendations[0]['letter']
            target_reason = recommendations[0]['reason']
            
            # 2. Display Dynamic Dashboard
            self._render_dashboard(recommendations, latest_feedback=None)
            
            print(f"🚀 NOW PRACTICING: '{current_target}'")
            print(f"💡 Why? {target_reason}")
            print("Press 'Q' to exit the learning loop.\n")
            
            # 3. Live Gesture Recognition & Assessment
            is_assessing = True
            latest_feedback = ""
            
            while is_assessing:
                success, frame = cap.read()
                if not success: break
                frame = cv2.flip(frame, 1)
                
                state = self.pipeline.process_frame(frame)
                
                # Render HUD
                cv2.putText(frame, f"Practice: {current_target}", (10, 40), cv2.FONT_HERSHEY_DUPLEX, 1, (255, 255, 0), 2)
                cv2.putText(frame, f"Goal: {target_reason}", (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
                
                if state["stable_prediction"]:
                    predicted = state["stable_prediction"]
                    is_correct = (predicted == current_target)
                    confidence = state["confidence"]
                    
                    # 4. Generate Personalized Feedback
                    if is_correct:
                        latest_feedback = f"✅ Perfect execution of '{current_target}'! Confidence: {confidence*100:.1f}%"
                    else:
                        latest_feedback = f"❌ AI stabilized on '{predicted}', but we needed '{current_target}'."
                        
                    cv2.putText(frame, "LOCKED!", (250, 240), cv2.FONT_HERSHEY_DUPLEX, 2, (0, 255, 0) if is_correct else (0, 0, 255), 3)
                    cv2.imshow("Adaptive Learning Cycle", frame)
                    cv2.waitKey(1000) # Pause screen for 1 second so user sees the LOCK
                    
                    # 5. Store Attempt in History
                    with open(self.history_file, 'r') as f:
                        history = json.load(f)
                        
                    history.append({
                        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "expected_gesture": current_target,
                        "predicted_gesture": predicted,
                        "is_correct": is_correct,
                        "confidence_score": confidence
                    })
                    
                    with open(self.history_file, 'w') as f:
                        json.dump(history, f, indent=4)
                        
                    # 6. Update Learner Profile
                    self.profile.update_profile(current_target, is_correct, confidence)
                    
                    # Break out of inner webcam loop to trigger next cycle
                    is_assessing = False 
                    
                else:
                    if state["raw_prediction"]:
                        cv2.putText(frame, f"Detecting: {state['raw_prediction']}...", (10, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
                    cv2.imshow("Adaptive Learning Cycle", frame)

                # Exit Condition
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    print("\nExiting Adaptive Learning Cycle. See you next time!")
                    cap.release()
                    cv2.destroyAllWindows()
                    return

if __name__ == "__main__":
    engine = AdaptiveLearningCycle()
    engine.start_cycle()