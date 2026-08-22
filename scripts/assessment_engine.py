import cv2
import time
import json
import os
import random
from ai_pipeline import SignLanguagePipeline

RECORD_FILE = "assessment_history.json"

class AssessmentEngine:
    def __init__(self):
        self.pipeline = SignLanguagePipeline()
        self.session_attempts = 0
        self.session_correct = 0

    def assess_attempt(self, expected_gesture, frame):
        """Processes a frame, compares with expected gesture, and returns an Assessment Record."""
        start_time = time.perf_counter()
        
        # 1. Live Prediction
        result = self.pipeline.predict(frame)
        
        end_time = time.perf_counter()
        time_taken = round(end_time - start_time, 3)
        
        self.session_attempts += 1
        
        predicted_gesture = "None"
        confidence = 0.0
        is_correct = False
        
        if result["status"] == "success":
            predicted_gesture = result["prediction"]
            confidence = result["confidence"]
            # 2. Gesture Comparison
            is_correct = (predicted_gesture == expected_gesture)
            
        if is_correct:
            self.session_correct += 1
            
        # 3. Accuracy Score Calculation
        session_accuracy = round((self.session_correct / self.session_attempts) * 100, 2)
        
        # 4. Assessment Result Object
        assessment_record = {
            "expected_gesture": expected_gesture,
            "predicted_gesture": predicted_gesture,
            "is_correct": is_correct,
            "confidence_score": confidence,
            "time_taken_sec": time_taken,
            "attempt_number": self.session_attempts,
            "session_accuracy": session_accuracy,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        
        return assessment_record

    def save_record(self, record):
        """Appends the assessment record to our JSON database."""
        records = []
        if os.path.exists(RECORD_FILE):
            with open(RECORD_FILE, 'r') as f:
                try:
                    records = json.load(f)
                except json.JSONDecodeError:
                    pass
                    
        records.append(record)
        
        with open(RECORD_FILE, 'w') as f:
            json.dump(records, f, indent=4)

# --- Interactive Module to Generate Data ---
if __name__ == "__main__":
    engine = AssessmentEngine()
    alphabets = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    cap = cv2.VideoCapture(0)
    
    print("\n--- Assessment Engine Live ---")
    print("Show the requested sign. Press SPACE to lock in your answer. Press Q to quit.")
    
    current_target = random.choice(alphabets)
    
    while True:
        success, frame = cap.read()
        if not success: break
        frame = cv2.flip(frame, 1)
        
        cv2.putText(frame, f"ASSESSMENT: Please Sign '{current_target}'", (10, 50), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 0, 0), 2)
        cv2.putText(frame, "Press SPACE to submit | Q to exit", (10, 450), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)
        cv2.imshow("Sign Accuracy Assessment", frame)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord(' '):
            # Generate the Assessment Record
            record = engine.assess_attempt(current_target, frame)
            engine.save_record(record)
            
            print(f"\nAttempt #{record['attempt_number']} logged!")
            print(f"Expected: {record['expected_gesture']} | Predicted: {record['predicted_gesture']} | Correct: {record['is_correct']}")
            
            # Move to next letter
            current_target = random.choice(alphabets)
            
        elif key == ord('q'):
            break
            
    cap.release()
    cv2.destroyAllWindows()