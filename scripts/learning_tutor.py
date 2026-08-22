import cv2
import pandas as pd
import time
import os
import random
from ai_pipeline import SignLanguagePipeline

# Ensure the database (CSV file) exists for tracking progress
DB_FILE = "student_progress.csv"
if not os.path.exists(DB_FILE):
    df = pd.DataFrame(columns=["Timestamp", "Target_Alphabet", "Predicted_Alphabet", "Is_Correct", "Confidence", "Inference_Time_ms"])
    df.to_csv(DB_FILE, index=False)

class SignLanguageTutor:
    def __init__(self):
        # Import the AI Black-Box we built in the last sprint
        self.pipeline = SignLanguagePipeline()
        self.alphabets = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
        self.session_attempts = 0
        self.session_correct = 0

    def log_attempt(self, target, predicted, is_correct, confidence, inference_time):
        """Saves every single practice attempt to our CSV database for the Analytics Dashboard."""
        data = {
            "Timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "Target_Alphabet": target,
            "Predicted_Alphabet": predicted,
            "Is_Correct": is_correct,
            "Confidence": confidence,
            "Inference_Time_ms": inference_time
        }
        df = pd.DataFrame([data])
        df.to_csv(DB_FILE, mode='a', header=False, index=False)

    def start_practice(self):
        cap = cv2.VideoCapture(0)
        current_target = random.choice(self.alphabets)
        print(f"\n--- Practice Started! ---")
        print("Follow the on-screen instructions.")
        
        feedback = ""
        feedback_color = (255, 255, 255)
        feedback_time = 0

        while True:
            success, frame = cap.read()
            if not success: break
            
            # Flip frame so it acts like a mirror
            frame = cv2.flip(frame, 1)
            
            # Pass the frame into your AI Engine
            result = self.pipeline.predict(frame)
            
            prediction = "None"
            confidence = 0.0
            
            if result["status"] == "success":
                prediction = result["prediction"]
                confidence = result["confidence"]
            
            # --- UI RENDERING ---
            cv2.putText(frame, f"Please Sign: {current_target}", (10, 50), cv2.FONT_HERSHEY_DUPLEX, 1.2, (255, 100, 100), 2)
            cv2.putText(frame, f"AI Sees: {prediction} ({confidence*100:.0f}%)", (10, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            
            # Instructions Panel
            cv2.rectangle(frame, (0, 430), (640, 480), (0,0,0), -1)
            cv2.putText(frame, "Press SPACE to submit answer | N to skip | Q to quit", (20, 460), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1)
            
            # Feedback Pop-up Animation
            if time.time() - feedback_time < 2:
                cv2.putText(frame, feedback, (150, 250), cv2.FONT_HERSHEY_DUPLEX, 2, feedback_color, 4)
            
            cv2.imshow("Sign Language Tutor Module", frame)
            
            # --- GAME LOGIC ---
            key = cv2.waitKey(1) & 0xFF
            if key == ord(' '):  # User submitted their answer
                if result["status"] == "error":
                    feedback = "NO HAND DETECTED!"
                    feedback_color = (0, 0, 255)
                    feedback_time = time.time()
                    continue

                is_correct = (prediction == current_target)
                self.session_attempts += 1
                
                if is_correct:
                    self.session_correct += 1
                    feedback = "CORRECT!"
                    feedback_color = (0, 255, 0)
                else:
                    feedback = "INCORRECT"
                    feedback_color = (0, 0, 255)
                    
                feedback_time = time.time()
                
                # Log Data for Task 2
                self.log_attempt(current_target, prediction, is_correct, confidence, result.get("inference_time_ms", 0))
                
                # Auto-Next Question on correct answer
                if is_correct:
                    current_target = random.choice(self.alphabets)
                    
            elif key == ord('n'): # Skip Letter
                current_target = random.choice(self.alphabets)
                feedback = f"Skipped! Next: {current_target}"
                feedback_color = (255, 255, 0)
                feedback_time = time.time()
                
            elif key == ord('q'): # Quit game
                break
                
        cap.release()
        cv2.destroyAllWindows()
        
        # Print End of Session Stats
        if self.session_attempts > 0:
            acc = (self.session_correct / self.session_attempts) * 100
            print(f"\nSession Complete! Accuracy: {acc:.2f}% ({self.session_correct}/{self.session_attempts})")

if __name__ == "__main__":
    tutor = SignLanguageTutor()
    tutor.start_practice()