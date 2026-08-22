import cv2
import time
import numpy as np
import random
from temporal_buffer import TemporalBuffer
from ai_pipeline import SignLanguagePipeline

class AdvancedAssessmentEngine:
    def __init__(self):
        self.pipeline = SignLanguagePipeline()
        # Initialize the Temporal Buffer to hold exactly 20 frames of motion
        self.buffer = TemporalBuffer(max_frames=20)

    def calculate_stability(self, sequence_tensor):
        """
        Measures gesture stability.
        Calculates the mathematical variance of the hand coordinates over time.
        Lower variance = a steadier hand = higher stability score.
        """
        if sequence_tensor is None:
            return 0.0
        
        # Calculate variance along the time axis
        variances = np.var(sequence_tensor, axis=0)
        mean_variance = np.mean(variances)
        
        # Map the variance to a 0-100 score
        stability_score = max(0, 100 - (mean_variance * 5000))
        return min(100, round(stability_score, 2))

    def assess_live_motion(self, expected_gesture):
        """Runs the continuous motion assessment loop."""
        cap = cv2.VideoCapture(0)
        print(f"\n--- ADVANCED MOTION ASSESSMENT ---")
        print(f"Target: Sign '{expected_gesture}' and HOLD it steadily for the camera.")

        start_time = time.perf_counter()
        invalid_frames = 0
        confidences = []
        is_assessing = True
        
        while is_assessing:
            success, frame = cap.read()
            if not success: break
            frame = cv2.flip(frame, 1)
            
            # 1. Run Core Prediction
            result = self.pipeline.predict(frame)
            
            if result["status"] == "error":
                invalid_frames += 1
                cv2.putText(frame, "No hand detected...", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            else:
                prediction = result["prediction"]
                confidence = result["confidence"]
                
                # Extract raw features using the pipeline's internal logic to feed our Buffer
                img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                mp_results = self.pipeline.hands.process(img_rgb)
                if mp_results.multi_hand_landmarks:
                    features = self.pipeline._normalize_landmarks(mp_results.multi_hand_landmarks[0])
                    self.buffer.add_frame(features)
                
                # Track metrics if they are holding the right sign
                if prediction == expected_gesture:
                    confidences.append(confidence)
                    cv2.putText(frame, f"HOLD '{expected_gesture}': {confidence*100:.1f}%", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                else:
                    cv2.putText(frame, f"AI sees '{prediction}'. Adjust to '{expected_gesture}'", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

            # 2. Completion Condition: 20 successful frames captured
            if self.buffer.is_full() and len(confidences) >= 20:
                is_assessing = False

            cv2.imshow("Motion-Based Assessment", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        # --- CALCULATE FINAL MOTION METRICS ---
        end_time = time.perf_counter()
        time_taken = round(end_time - start_time, 2)
        
        sequence_tensor = self.buffer.get_sequence()
        stability = self.calculate_stability(sequence_tensor)
        avg_conf = round(np.mean(confidences) * 100, 2) if confidences else 0.0
        
        # Overall Score Formula: (Confidence 50%) + (Stability 30%) + (Speed 20%)
        speed_bonus = max(0, 100 - (time_taken * 5)) # Penalize if it takes too long
        overall_score = round((avg_conf * 0.5) + (stability * 0.3) + (speed_bonus * 0.2), 2)

        cap.release()
        cv2.destroyAllWindows()

        # Output the required SRS metrics
        print("\n" + "="*50)
        print(f" 📊 MOTION ASSESSMENT RESULTS FOR '{expected_gesture}' 📊")
        print("="*50)
        print(f"Time Taken to Complete      : {time_taken} seconds")
        print(f"Invalid Frames (No Hand)    : {invalid_frames}")
        print(f"Average Shape Confidence    : {avg_conf}%")
        print(f"Gesture Stability Score     : {stability}%")
        print("-" * 50)
        print(f"🌟 OVERALL SIGN SCORE       : {overall_score}/100")
        print("="*50 + "\n")

if __name__ == "__main__":
    engine = AdvancedAssessmentEngine()
    alphabets = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")
    engine.assess_live_motion(random.choice(alphabets))