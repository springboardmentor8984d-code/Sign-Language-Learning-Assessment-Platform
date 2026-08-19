import numpy as np
from typing import Dict, List, Any, Tuple
from app.ai.landmark_extractor import LandmarkExtractor

class SignAssessmentEngine:
    """
    Evaluates sign performance across 5 key dimensions:
    1. Hand Shape Accuracy
    2. Motion Accuracy
    3. Gesture Timing
    4. Position Accuracy
    5. Overall Sign Accuracy
    """
    
    @classmethod
    def evaluate(
        cls, 
        sign_name: str, 
        captured_landmarks: List[Dict[str, float]], 
        reference_landmarks: Dict[str, Any] = None,
        duration_seconds: float = 2.0
    ) -> Tuple[Dict[str, float], List[Dict[str, str]]]:
        if not captured_landmarks or len(captured_landmarks) < 21:
            return {
                "hand_shape_accuracy": 20.0,
                "motion_accuracy": 30.0,
                "gesture_timing": 40.0,
                "position_accuracy": 25.0,
                "overall_sign_accuracy": 26.5
            }, [{
                "type": "MISSING_COMPONENTS",
                "severity": "HIGH",
                "message": "Hand not clearly visible in camera frame",
                "correction_suggestion": "Position your hand fully within the camera boundary box"
            }]

        norm_pts = LandmarkExtractor.normalize_landmarks(captured_landmarks)
        extensions = LandmarkExtractor.calculate_finger_extensions(norm_pts)
        
        # Determine target signature for sign (e.g. A, B, C, Hello, Thank You, etc.)
        target_ext = cls._get_expected_extensions(sign_name)
        
        # Calculate Hand Shape Accuracy
        shape_diffs = []
        feedback = []
        
        for finger, expected in target_ext.items():
            actual = extensions.get(finger, 1.0)
            diff = abs(actual - expected)
            shape_diffs.append(diff)
            
            if diff > 0.4:
                feedback.append({
                    "type": "INCORRECT_HAND_SHAPE",
                    "severity": "MEDIUM",
                    "message": f"Your {finger} finger is {'too bent' if actual < expected else 'too straight'}",
                    "correction_suggestion": f"Adjust your {finger} finger to match the visual reference guide"
                })

        avg_shape_error = float(np.mean(shape_diffs))
        hand_shape_acc = max(10.0, min(99.0, 100.0 - (avg_shape_error * 70.0)))
        
        # Position Accuracy (wrist centered within comfort zone)
        raw_wrist_x = captured_landmarks[0].get("x", 0.5)
        raw_wrist_y = captured_landmarks[0].get("y", 0.5)
        pos_dist_from_center = np.sqrt((raw_wrist_x - 0.5)**2 + (raw_wrist_y - 0.5)**2)
        pos_acc = max(20.0, min(98.0, 100.0 - (pos_dist_from_center * 100.0)))
        if pos_acc < 65.0:
            feedback.append({
                "type": "INCORRECT_POSITION",
                "severity": "LOW",
                "message": "Hand is slightly off-center from optimal signing zone",
                "correction_suggestion": "Raise or center your hand in front of your chest area"
            })
            
        # Timing & Motion
        timing_acc = 92.0 if 1.2 <= duration_seconds <= 3.5 else (70.0 if duration_seconds < 1.2 else 80.0)
        if duration_seconds < 1.0:
            feedback.append({
                "type": "TIMING_ISSUES",
                "severity": "LOW",
                "message": "Gesture completed too quickly",
                "correction_suggestion": "Hold the sign steadily for at least 1.5 seconds"
            })

        motion_acc = max(40.0, min(99.0, (hand_shape_acc * 0.7 + pos_acc * 0.3)))
        
        # Overall Sign Accuracy
        overall_acc = round(
            (hand_shape_acc * 0.45) + 
            (motion_acc * 0.25) + 
            (pos_acc * 0.15) + 
            (timing_acc * 0.15), 
            1
        )
        
        if not feedback:
            feedback.append({
                "type": "PERFECT_EXECUTION",
                "severity": "LOW",
                "message": "Excellent execution! Hand shape, position, and timing align with standard ASL.",
                "correction_suggestion": "Maintain this crisp articulation as you practice fluid phrases"
            })

        metrics = {
            "hand_shape_accuracy": round(hand_shape_acc, 1),
            "motion_accuracy": round(motion_acc, 1),
            "gesture_timing": round(timing_acc, 1),
            "position_accuracy": round(pos_acc, 1),
            "overall_sign_accuracy": overall_acc
        }
        return metrics, feedback

    @staticmethod
    def _get_expected_extensions(sign_name: str) -> Dict[str, float]:
        s = sign_name.upper().strip()
        # Canonical finger extensions for key signs: (thumb, index, middle, ring, pinky)
        # > 1.2 = fully extended, < 0.8 = closed/curled
        profiles = {
            "A": {"thumb": 1.2, "index": 0.6, "middle": 0.6, "ring": 0.6, "pinky": 0.6},
            "B": {"thumb": 0.6, "index": 1.5, "middle": 1.5, "ring": 1.5, "pinky": 1.5},
            "C": {"thumb": 1.1, "index": 1.0, "middle": 1.0, "ring": 1.0, "pinky": 1.0},
            "D": {"thumb": 0.7, "index": 1.6, "middle": 0.7, "ring": 0.7, "pinky": 0.7},
            "E": {"thumb": 0.5, "index": 0.5, "middle": 0.5, "ring": 0.5, "pinky": 0.5},
            "F": {"thumb": 0.6, "index": 0.6, "middle": 1.5, "ring": 1.5, "pinky": 1.5},
            "HELLO": {"thumb": 1.2, "index": 1.5, "middle": 1.5, "ring": 1.5, "pinky": 1.5},
            "THANK YOU": {"thumb": 1.0, "index": 1.4, "middle": 1.4, "ring": 1.4, "pinky": 1.4},
            "YES": {"thumb": 0.7, "index": 0.6, "middle": 0.6, "ring": 0.6, "pinky": 0.6},
            "NO": {"thumb": 1.0, "index": 1.3, "middle": 1.3, "ring": 0.6, "pinky": 0.6},
            "PLEASE": {"thumb": 1.1, "index": 1.4, "middle": 1.4, "ring": 1.4, "pinky": 1.4},
            "HELP": {"thumb": 1.3, "index": 0.7, "middle": 0.7, "ring": 0.7, "pinky": 0.7}
        }
        return profiles.get(s, {"thumb": 1.0, "index": 1.2, "middle": 1.2, "ring": 0.8, "pinky": 0.8})
