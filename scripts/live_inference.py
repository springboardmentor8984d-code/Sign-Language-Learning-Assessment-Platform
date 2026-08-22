import cv2
import mediapipe as mp
import joblib
import numpy as np
import time

class SignLanguageDetector:
    def __init__(self, model_path='random_forest_v1.pkl'):
        # 1. Load the ML Brain
        self.model = joblib.load(model_path)
        
        # 2. Load the Computer Vision Engine
        self.mp_hands = mp.solutions.hands
        self.mp_draw = mp.solutions.drawing_utils
        self.hands = self.mp_hands.Hands(
            static_image_mode=False, 
            max_num_hands=1, 
            min_detection_confidence=0.5
        )

    def normalize_landmarks(self, hand_landmarks):
        """Converts raw landmarks into the exact format the AI expects."""
        features = []
        for lm in hand_landmarks.landmark:
            features.extend([lm.x, lm.y, lm.z])
            
        # Wrist is the first landmark (index 0, 1, 2 for x, y, z)
        wrist_x, wrist_y, wrist_z = features[0], features[1], features[2]
        
        normalized_features = []
        for i in range(0, len(features), 3):
            normalized_features.extend([
                features[i] - wrist_x,
                features[i+1] - wrist_y,
                features[i+2] - wrist_z
            ])
            
        max_val = max(abs(val) for val in normalized_features)
        if max_val > 0:
            normalized_features = [val / max_val for val in normalized_features]
            
        return normalized_features

    def run_camera(self):
        cap = cv2.VideoCapture(0)
        p_time = 0

        print("Press 'q' to quit the webcam feed.")
        
        while True:
            success, frame = cap.read()
            if not success:
                break
                
            img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = self.hands.process(img_rgb)
            
            if results.multi_hand_landmarks:
                for hand_lms in results.multi_hand_landmarks:
                    # Draw the skeleton
                    self.mp_draw.draw_landmarks(frame, hand_lms, self.mp_hands.HAND_CONNECTIONS)
                    
                    # Extract, normalize, and predict
                    features = self.normalize_landmarks(hand_lms)
                    # Reshape for a single prediction and bypass the feature name warning
                    feature_array = np.array(features).reshape(1, -1) 
                    
                    prediction = self.model.predict(feature_array)[0]
                    
                    # Display the prediction on the screen
                    cv2.putText(frame, f"Sign: {prediction}", (10, 120), 
                                cv2.FONT_HERSHEY_SIMPLEX, 3, (0, 255, 0), 4)

            # Calculate FPS
            c_time = time.time()
            fps = 1 / (c_time - p_time) if (c_time - p_time) > 0 else 0
            p_time = c_time
            cv2.putText(frame, f"FPS: {int(fps)}", (10, 40), cv2.FONT_HERSHEY_PLAIN, 2, (255, 0, 0), 2)

            cv2.imshow("Live ASL Recognition", frame)
            
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
                
        cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    detector = SignLanguageDetector()
    detector.run_camera()