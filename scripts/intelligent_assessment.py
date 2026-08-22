import cv2
import time
import json
import random
from realtime_pipeline import RealTimePipeline

class IntelligentAssessmentEngine:
    def __init__(self):
        self.pipeline = RealTimePipeline(stabilization_frames=15) # Needs 15 stable frames to accept
        
    def start_assessment(self, expected_gesture):
        cap = cv2.VideoCapture(0)
        print(f"\n--- INTELLIGENT ASSESSMENT STARTING ---")
        print(f"Target Gesture: '{expected_gesture}'")
        
        start_time = time.perf_counter()
        unstable_frames_count = 0
        dynamic_feedback = set()
        
        is_complete = False
        assessment_record = {}

        while not is_complete:
            success, frame = cap.read()
            if not success: break
            frame = cv2.flip(frame, 1)
            
            # 1. Run Pipeline
            state = self.pipeline.process_frame(frame)
            
            # 2. Dynamic Rule-Based Feedback Layer
            if state["feedback"]:
                for msg in state["feedback"]:
                    dynamic_feedback.add(msg)
                    
            if state["raw_prediction"] and not state["stable_prediction"]:
                unstable_frames_count += 1
                
            # 3. HUD (Heads Up Display)
            cv2.putText(frame, f"Sign: {expected_gesture}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 1, (255,0,0), 2)
            cv2.putText(frame, f"FPS: {state['fps']} | Latency: {state['latency_ms']}ms", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0,255,0), 2)
            
            if state["stable_prediction"]:
                cv2.putText(frame, f"LOCKED: {state['stable_prediction']} ({state['confidence']*100:.1f}%)", (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 3)
            else:
                cv2.putText(frame, f"Detecting: {state['raw_prediction']}", (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,255), 2)
                
            cv2.imshow("Intelligent Assessment Engine", frame)
            
            # 4. Completion & Scoring Logic
            if state["stable_prediction"]:
                end_time = time.perf_counter()
                time_required = round(end_time - start_time, 2)
                
                is_correct = (state["stable_prediction"] == expected_gesture)
                
                # Dynamic Behavioral Feedback rules
                if unstable_frames_count > 30:
                    dynamic_feedback.add("Your hand moved heavily before the prediction stabilized.")
                if time_required > 10.0:
                    dynamic_feedback.add("Try to form the sign faster next time.")
                if not dynamic_feedback and is_correct:
                    dynamic_feedback.add("Perfect execution! Excellent stability and placement.")
                
                # Stability Score Calculation
                stability_score = max(0, 100 - (unstable_frames_count * 2))
                overall_score = round((state["confidence"] * 50) + (stability_score * 0.5), 2) if is_correct else 0
                
                assessment_record = {
                    "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "expected_gesture": expected_gesture,
                    "predicted_gesture": state["stable_prediction"],
                    "is_correct": is_correct,
                    "confidence_score": state["confidence"],
                    "time_required_sec": time_required,
                    "unstable_frames": unstable_frames_count,
                    "gesture_stability_score": stability_score,
                    "overall_assessment_score": overall_score,
                    "dynamic_feedback": list(dynamic_feedback)
                }
                is_complete = True
                
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
                
        cap.release()
        cv2.destroyAllWindows()
        return assessment_record

if __name__ == "__main__":
    engine = IntelligentAssessmentEngine()
    alphabets = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    target = random.choice(alphabets)
    
    result = engine.start_assessment(target)
    
    if result:
        print("\n" + "="*60)
        print(" 📄 STRUCTURED ASSESSMENT RECORD (JSON) 📄")
        print("="*60)
        print(json.dumps(result, indent=4))
        print("="*60 + "\n")