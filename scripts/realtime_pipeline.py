import cv2
import mediapipe as mp
import joblib
import numpy as np
import time
from collections import deque

class RealTimePipeline:
    def __init__(self, model_path='random_forest_v1.pkl', stabilization_frames=10):
        print("Initializing Real-Time Holistic Pipeline...")
        try:
            self.model = joblib.load(model_path)
        except FileNotFoundError as e:
            raise FileNotFoundError(
                f"Model file '{model_path}' not found. The server can't start "
                "without a trained classifier. See README.md section 3 "
                "('Get a trained model into place') for how to add or "
                "regenerate it."
            ) from e
        self.mp_holistic = mp.solutions.holistic
        self.holistic = self.mp_holistic.Holistic(
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        # Temporal & Stabilization Infrastructure
        self.stabilization_frames = stabilization_frames
        self.prediction_buffer = deque(maxlen=stabilization_frames)
        self.feature_buffer = deque(maxlen=30) # For future sequence models
        
    def _normalize_landmarks(self, hand_landmarks):
        """Reusing your proven normalization math."""
        features = []
        for lm in hand_landmarks.landmark:
            features.extend([lm.x, lm.y, lm.z])
        wrist_x, wrist_y, wrist_z = features[0], features[1], features[2]
        normalized = []
        for i in range(0, len(features), 3):
            normalized.extend([features[i] - wrist_x, features[i+1] - wrist_y, features[i+2] - wrist_z])
        max_val = max(abs(v) for v in normalized)
        if max_val > 0:
            normalized = [v / max_val for v in normalized]
        return normalized

    def validate_frame(self, results):
        """State-based rule evaluation for graceful error handling."""
        feedback = []
        
        # 1. No Person Detected
        if not results.pose_landmarks:
            return False, ["No person detected in the frame."]
            
        # 2. Partial Body Visibility (Checking shoulders)
        left_shoulder = results.pose_landmarks.landmark[self.mp_holistic.PoseLandmark.LEFT_SHOULDER]
        right_shoulder = results.pose_landmarks.landmark[self.mp_holistic.PoseLandmark.RIGHT_SHOULDER]
        if left_shoulder.visibility < 0.5 or right_shoulder.visibility < 0.5:
            feedback.append("Please keep your upper body fully visible inside the camera frame.")
            
        # 3. No Hands Detected
        if not results.right_hand_landmarks and not results.left_hand_landmarks:
            feedback.append("No hands detected.")
            return False, feedback
            
        # 4. Partial Hand Visibility / Edge Proximity
        # NOTE: checks whichever hand was actually detected — MediaPipe classifies
        # handedness from the camera's perspective, which is inverted from what
        # you'd expect on a mirrored/selfie-style preview (like this app's).
        # A naively "right-hand-only" check silently fails for most users.
        detected_hand = results.right_hand_landmarks or results.left_hand_landmarks
        if detected_hand:
            wrist = detected_hand.landmark[0]
            if wrist.x < 0.1 or wrist.x > 0.9 or wrist.y < 0.1 or wrist.y > 0.9:
                feedback.append("Move your hand closer to the center of the frame.")

        return True, feedback

    def process_frame(self, frame):
        """Processes a single frame and updates the temporal buffers."""
        start_time = time.perf_counter()
        img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.holistic.process(img_rgb)
        
        is_valid, feedback = self.validate_frame(results)
        
        prediction = None
        confidence = 0.0
        stable_prediction = None

        detected_hand = results.right_hand_landmarks or results.left_hand_landmarks
        if is_valid and detected_hand:
            features = self._normalize_landmarks(detected_hand)
            self.feature_buffer.append(features) # Save to Temporal Buffer
            
            feature_array = np.array(features).reshape(1, -1)
            raw_prediction = self.model.predict(feature_array)[0]
            probabilities = self.model.predict_proba(feature_array)[0]
            
            prediction = str(raw_prediction)
            confidence = np.max(probabilities)
            
            # STABLE GESTURE DETECTION (Debouncing)
            self.prediction_buffer.append(prediction)
            if len(self.prediction_buffer) == self.stabilization_frames:
                # If all recent frames predict the exact same letter, it is stable
                if len(set(self.prediction_buffer)) == 1:
                    stable_prediction = prediction
        else:
            self.prediction_buffer.clear() # Break stability if frame goes invalid
            
        end_time = time.perf_counter()
        latency_ms = round((end_time - start_time) * 1000, 2)
        fps = round(1000 / latency_ms) if latency_ms > 0 else 0
        
        return {
            "is_valid": is_valid,
            "feedback": feedback,
            "raw_prediction": prediction,
            "stable_prediction": stable_prediction,
            "confidence": round(float(confidence), 4),
            "latency_ms": latency_ms,
            "fps": fps,
            # Raw landmark points (with .x/.y/.z), not the flattened/normalized
            # feature vector used for prediction — needed by FeedbackEngine's
            # structural rules (e.g. "is the index finger up").
            "raw_hand_landmarks": detected_hand.landmark if detected_hand else None,
        }