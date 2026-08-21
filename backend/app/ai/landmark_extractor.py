import numpy as np
from typing import List, Dict, Any, Optional

class LandmarkExtractor:
    """
    Extracts and normalizes 21 Hand Landmarks & Pose keypoints
    Thumb: 1-4, Index: 5-8, Middle: 9-12, Ring: 13-16, Pinky: 17-20, Wrist: 0
    """
    @staticmethod
    def normalize_landmarks(landmarks: List[Dict[str, float]]) -> np.ndarray:
        if not landmarks or len(landmarks) < 21:
            return np.zeros((21, 3))
        
        pts = np.array([[lm.get("x", 0.0), lm.get("y", 0.0), lm.get("z", 0.0)] for lm in landmarks[:21]])
        wrist = pts[0].copy()
        pts -= wrist  # Center to wrist
        
        # Scale invariant to palm size (wrist to middle MCP index 9)
        palm_size = np.linalg.norm(pts[9])
        if palm_size > 1e-6:
            pts /= palm_size
        return pts

    @staticmethod
    def calculate_finger_extensions(norm_pts: np.ndarray) -> Dict[str, float]:
        """
        Returns extension factor (0.0=curled, 1.0=extended) for each of the 5 fingers
        """
        # Distances from wrist(0) to fingertips vs MCP joints
        wrist = norm_pts[0]
        fingers = {
            "thumb": float(np.linalg.norm(norm_pts[4] - norm_pts[2])),
            "index": float(np.linalg.norm(norm_pts[8] - wrist) / (np.linalg.norm(norm_pts[5] - wrist) + 1e-5)),
            "middle": float(np.linalg.norm(norm_pts[12] - wrist) / (np.linalg.norm(norm_pts[9] - wrist) + 1e-5)),
            "ring": float(np.linalg.norm(norm_pts[16] - wrist) / (np.linalg.norm(norm_pts[13] - wrist) + 1e-5)),
            "pinky": float(np.linalg.norm(norm_pts[20] - wrist) / (np.linalg.norm(norm_pts[17] - wrist) + 1e-5)),
        }
        return fingers
