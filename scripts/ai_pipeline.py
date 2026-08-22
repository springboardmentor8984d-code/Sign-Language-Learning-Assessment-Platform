import cv2
import mediapipe as mp
import joblib
import numpy as np
import time

class SignLanguagePipeline:
    def __init__(self, model_path='random_forest_v1.pkl', model_version="1.0"):
        """Initializes the AI Engine, loads the model, and boots up MediaPipe."""
        print(f"Loading AI Pipeline (Model v{model_version})...")
        self.model_version = model_version
        self.model = joblib.load(model_path)
        
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False, 
            max_num_hands=1, 
            min_detection_confidence=0.5
        )

    def _normalize_landmarks(self, hand_landmarks):
        """Internal helper function to mathematical normalize 3D coordinates."""
        features = []
        for lm in hand_landmarks.landmark:
            features.extend([lm.x, lm.y, lm.z])
            
        wrist_x, wrist_y, wrist_z = features[0], features[1], features[2]
        
        normalized = []
        for i in range(0, len(features), 3):
            normalized.extend([
                features[i] - wrist_x,
                features[i+1] - wrist_y,
                features[i+2] - wrist_z
            ])
            
        max_val = max(abs(v) for v in normalized)
        if max_val > 0:
            normalized = [v / max_val for v in normalized]
            
        return normalized

    def predict(self, frame):
        """
        The single entry point for backend developers.
        Accepts a cv2 image frame and returns a structured dictionary.
        """
        start_time = time.perf_counter()
        
        # 1. Graceful Rejection: Invalid Frame
        if frame is None:
            return {"status": "error", "message": "Invalid or empty frame received."}
            
        img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # 2. Hand Detection
        results = self.hands.process(img_rgb)
        
        # 3. Graceful Rejection: No Hand
        if not results.multi_hand_landmarks:
            return {"status": "error", "message": "No hand detected."}
            
        # 4. Feature Extraction & Normalization
        hand_lms = results.multi_hand_landmarks[0]
        features = self._normalize_landmarks(hand_lms)
        feature_array = np.array(features).reshape(1, -1)
        
        # 5. Prediction & Confidence Scoring
        prediction = self.model.predict(feature_array)[0]
        
        # predict_proba returns an array of probabilities for all classes
        # We take the maximum probability as our confidence score
        probabilities = self.model.predict_proba(feature_array)[0]
        confidence = np.max(probabilities)
        
        end_time = time.perf_counter()
        inference_time_ms = round((end_time - start_time) * 1000, 2)
        
        # 6. Structured Output
        return {
            "status": "success",
            "prediction": str(prediction),
            "confidence": round(float(confidence), 4),
            "model_version": self.model_version,
            "inference_time_ms": inference_time_ms
        }