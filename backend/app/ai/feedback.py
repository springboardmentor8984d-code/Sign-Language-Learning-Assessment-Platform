import numpy as np
from typing import Dict, List, Tuple, Optional, Any

def calculate_angle(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """
    Calculates angle in degrees at joint b between segment vectors ba (a - b) and bc (c - b).
    Uses dot product and arccos with zero-division and clamp safeguards against NaN.
    """
    a_arr = np.array(a, dtype=np.float64)
    b_arr = np.array(b, dtype=np.float64)
    c_arr = np.array(c, dtype=np.float64)
    
    v1 = a_arr - b_arr
    v2 = c_arr - b_arr
    
    v1_norm = np.linalg.norm(v1)
    v2_norm = np.linalg.norm(v2)
    
    if v1_norm == 0.0 or v2_norm == 0.0:
        return 0.0
        
    dot_product = np.dot(v1, v2)
    cosine_angle = dot_product / (v1_norm * v2_norm)
    cosine_angle = np.clip(cosine_angle, -1.0, 1.0)
    
    angle_rad = np.arccos(cosine_angle)
    angle_deg = np.degrees(angle_rad)
    
    if np.isnan(angle_deg):
        return 0.0
        
    return float(angle_deg)


def calculate_finger_angles(landmarks: np.ndarray) -> Dict[str, float]:
    """
    Calculates PIP joint angles, thumb angles, and web angles for 21 MediaPipe hand landmarks.
    Landmarks array shape: (21, 3)
    """
    if len(landmarks) < 21:
        return {}
        
    angles = {
        "thumb_ip": calculate_angle(landmarks[2], landmarks[3], landmarks[4]),
        "index_pip": calculate_angle(landmarks[5], landmarks[6], landmarks[7]),
        "middle_pip": calculate_angle(landmarks[9], landmarks[10], landmarks[11]),
        "ring_pip": calculate_angle(landmarks[13], landmarks[14], landmarks[15]),
        "pinky_pip": calculate_angle(landmarks[17], landmarks[18], landmarks[19]),
    }
    
    # Thumb-Index web angle
    thumb_vec = landmarks[4] - landmarks[2]
    index_vec = landmarks[8] - landmarks[5]
    thumb_norm = np.linalg.norm(thumb_vec)
    index_norm = np.linalg.norm(index_vec)
    
    if thumb_norm > 0 and index_norm > 0:
        cos_web = np.clip(np.dot(thumb_vec, index_vec) / (thumb_norm * index_norm), -1.0, 1.0)
        web_deg = float(np.degrees(np.arccos(cos_web)))
        angles["thumb_index"] = 0.0 if np.isnan(web_deg) else web_deg
    else:
        angles["thumb_index"] = 0.0

    # Index-Middle web angle
    mid_vec = landmarks[12] - landmarks[9]
    mid_norm = np.linalg.norm(mid_vec)
    if index_norm > 0 and mid_norm > 0:
        cos_im = np.clip(np.dot(index_vec, mid_vec) / (index_norm * mid_norm), -1.0, 1.0)
        im_deg = float(np.degrees(np.arccos(cos_im)))
        angles["index_middle"] = 0.0 if np.isnan(im_deg) else im_deg
    else:
        angles["index_middle"] = 0.0
        
    return angles


# Comprehensive Joint Angle & Hand Shape Rules for 26 ASL Letters + 10 Dynamic Words
SIGN_RULES: Dict[str, Dict[str, Tuple[float, float, str, str]]] = {
    # Format: "rule_key": (min_angle, max_angle, low_hint, high_hint)
    # Letters (A-Z)
    "A": {
        "index_pip": (30.0, 100.0, "Straighten index finger slightly", "Curl index finger into fist"),
        "middle_pip": (30.0, 100.0, "Straighten middle finger slightly", "Curl middle finger into fist"),
        "ring_pip": (30.0, 100.0, "Straighten ring finger slightly", "Curl ring finger into fist"),
        "pinky_pip": (30.0, 100.0, "Straighten pinky finger slightly", "Curl pinky finger into fist"),
        "thumb_ip": (130.0, 180.0, "Extend thumb upright beside index finger", "Keep thumb straight alongside palm"),
    },
    "B": {
        "index_pip": (145.0, 180.0, "Straighten index finger fully upward", "Index finger is overextended"),
        "middle_pip": (145.0, 180.0, "Straighten middle finger fully upward", "Middle finger is overextended"),
        "ring_pip": (145.0, 180.0, "Straighten ring finger fully upward", "Ring finger is overextended"),
        "pinky_pip": (145.0, 180.0, "Straighten pinky finger fully upward", "Pinky finger is overextended"),
        "thumb_index": (0.0, 45.0, "Tuck thumb closely across front of palm", "Bring thumb in closer to palm"),
    },
    "C": {
        "index_pip": (85.0, 145.0, "Curve index finger into a 'C' arc", "Relax index finger curve slightly"),
        "middle_pip": (85.0, 145.0, "Curve middle finger into a 'C' arc", "Relax middle finger curve slightly"),
        "ring_pip": (85.0, 145.0, "Curve ring finger into a 'C' arc", "Relax ring finger curve slightly"),
        "pinky_pip": (85.0, 145.0, "Curve pinky finger into a 'C' arc", "Relax pinky finger curve slightly"),
        "thumb_index": (35.0, 95.0, "Open thumb wider from index to form 'C'", "Bring thumb closer to index finger"),
    },
    "D": {
        "index_pip": (145.0, 180.0, "Extend index finger straight up", "Index finger should be straight"),
        "middle_pip": (30.0, 110.0, "Straighten middle finger to touch thumb", "Curl middle finger tip to touch thumb"),
        "ring_pip": (30.0, 110.0, "Straighten ring finger slightly", "Curl ring finger toward palm"),
        "pinky_pip": (30.0, 110.0, "Straighten pinky finger slightly", "Curl pinky finger toward palm"),
    },
    "E": {
        "index_pip": (30.0, 85.0, "Extend index finger slightly", "Tightly curl index finger down"),
        "middle_pip": (30.0, 85.0, "Extend middle finger slightly", "Tightly curl middle finger down"),
        "ring_pip": (30.0, 85.0, "Extend ring finger slightly", "Tightly curl ring finger down"),
        "pinky_pip": (30.0, 85.0, "Extend pinky finger slightly", "Tightly curl pinky finger down"),
    },
    "F": {
        "index_pip": (60.0, 120.0, "Touch index tip to thumb tip", "Curl index tip down to touch thumb"),
        "middle_pip": (145.0, 180.0, "Extend middle finger straight up", "Keep middle finger extended"),
        "ring_pip": (145.0, 180.0, "Extend ring finger straight up", "Keep ring finger extended"),
        "pinky_pip": (145.0, 180.0, "Extend pinky finger straight up", "Keep pinky finger extended"),
    },
    "G": {
        "index_pip": (145.0, 180.0, "Point index finger straight forward", "Keep index finger extended"),
        "middle_pip": (30.0, 95.0, "Uncurl middle finger slightly", "Curl middle finger back into fist"),
        "ring_pip": (30.0, 95.0, "Uncurl ring finger slightly", "Curl ring finger back into fist"),
        "pinky_pip": (30.0, 95.0, "Uncurl pinky finger slightly", "Curl pinky finger back into fist"),
    },
    "H": {
        "index_pip": (145.0, 180.0, "Extend index finger horizontally", "Keep index finger straight"),
        "middle_pip": (145.0, 180.0, "Extend middle finger beside index", "Keep middle finger straight"),
        "ring_pip": (30.0, 95.0, "Uncurl ring finger slightly", "Curl ring finger into palm"),
        "pinky_pip": (30.0, 95.0, "Uncurl pinky finger slightly", "Curl pinky finger into palm"),
    },
    "I": {
        "pinky_pip": (145.0, 180.0, "Extend pinky finger straight up", "Keep pinky finger extended straight"),
        "index_pip": (30.0, 95.0, "Uncurl index finger slightly", "Curl index finger into fist"),
        "middle_pip": (30.0, 95.0, "Uncurl middle finger slightly", "Curl middle finger into fist"),
        "ring_pip": (30.0, 95.0, "Uncurl ring finger slightly", "Curl ring finger into fist"),
    },
    "J": {
        "pinky_pip": (140.0, 180.0, "Extend pinky finger to draw 'J' hook", "Keep pinky finger straight while moving"),
        "index_pip": (30.0, 95.0, "Uncurl index finger slightly", "Curl index finger into fist"),
        "middle_pip": (30.0, 95.0, "Uncurl middle finger slightly", "Curl middle finger into fist"),
    },
    "K": {
        "index_pip": (145.0, 180.0, "Extend index finger straight up", "Keep index finger extended"),
        "middle_pip": (100.0, 155.0, "Straighten middle finger angled forward", "Angle middle finger forward from index"),
        "ring_pip": (30.0, 95.0, "Uncurl ring finger slightly", "Curl ring finger into fist"),
        "pinky_pip": (30.0, 95.0, "Uncurl pinky finger slightly", "Curl pinky finger into fist"),
    },
    "L": {
        "index_pip": (145.0, 180.0, "Extend index finger straight up", "Keep index finger extended"),
        "thumb_index": (55.0, 110.0, "Extend thumb wider to 90 degrees for 'L'", "Bring thumb slightly closer to index"),
        "middle_pip": (30.0, 95.0, "Uncurl middle finger slightly", "Curl middle finger into palm"),
        "ring_pip": (30.0, 95.0, "Uncurl ring finger slightly", "Curl ring finger into palm"),
        "pinky_pip": (30.0, 95.0, "Uncurl pinky finger slightly", "Curl pinky finger into palm"),
    },
    "M": {
        "index_pip": (60.0, 125.0, "Straighten index finger slightly", "Drape index finger over tucked thumb"),
        "middle_pip": (60.0, 125.0, "Straighten middle finger slightly", "Drape middle finger over tucked thumb"),
        "ring_pip": (60.0, 125.0, "Straighten ring finger slightly", "Drape ring finger over tucked thumb"),
        "pinky_pip": (30.0, 95.0, "Uncurl pinky finger slightly", "Curl pinky finger into palm under thumb"),
    },
    "N": {
        "index_pip": (60.0, 125.0, "Straighten index finger slightly", "Drape index finger over tucked thumb"),
        "middle_pip": (60.0, 125.0, "Straighten middle finger slightly", "Drape middle finger over tucked thumb"),
        "ring_pip": (30.0, 95.0, "Uncurl ring finger slightly", "Curl ring finger into palm under thumb"),
        "pinky_pip": (30.0, 95.0, "Uncurl pinky finger slightly", "Curl pinky finger into palm under thumb"),
    },
    "O": {
        "index_pip": (65.0, 130.0, "Straighten index finger slightly", "Touch index fingertip to thumb tip"),
        "middle_pip": (65.0, 130.0, "Straighten middle finger slightly", "Touch middle fingertip to thumb tip"),
        "ring_pip": (65.0, 130.0, "Straighten ring finger slightly", "Touch ring fingertip to thumb tip"),
        "pinky_pip": (65.0, 130.0, "Straighten pinky finger slightly", "Touch pinky fingertip to thumb tip"),
    },
    "P": {
        "index_pip": (135.0, 180.0, "Extend index finger pointing down", "Keep index finger straight while pointing down"),
        "middle_pip": (90.0, 150.0, "Angle middle finger forward and down", "Angle middle finger toward thumb"),
        "ring_pip": (30.0, 95.0, "Uncurl ring finger slightly", "Curl ring finger into fist"),
    },
    "Q": {
        "index_pip": (140.0, 180.0, "Point index finger downward", "Keep index finger pointing downward"),
        "middle_pip": (30.0, 95.0, "Uncurl middle finger slightly", "Curl middle finger into palm"),
        "ring_pip": (30.0, 95.0, "Uncurl ring finger slightly", "Curl ring finger into palm"),
    },
    "R": {
        "index_pip": (140.0, 180.0, "Extend index finger straight", "Keep index finger straight"),
        "middle_pip": (140.0, 180.0, "Extend middle finger straight", "Cross middle finger behind index"),
        "index_middle": (0.0, 22.0, "Cross index and middle finger tightly", "Bring index and middle finger together"),
        "ring_pip": (30.0, 95.0, "Uncurl ring finger slightly", "Curl ring finger into palm"),
        "pinky_pip": (30.0, 95.0, "Uncurl pinky finger slightly", "Curl pinky finger into palm"),
    },
    "S": {
        "index_pip": (30.0, 85.0, "Extend index finger slightly", "Make a tight fist with all fingers"),
        "middle_pip": (30.0, 85.0, "Extend middle finger slightly", "Make a tight fist with all fingers"),
        "ring_pip": (30.0, 85.0, "Extend ring finger slightly", "Make a tight fist with all fingers"),
        "pinky_pip": (30.0, 85.0, "Extend pinky finger slightly", "Make a tight fist with all fingers"),
    },
    "T": {
        "index_pip": (40.0, 95.0, "Uncurl index finger slightly", "Curl index finger over tucked thumb"),
        "middle_pip": (30.0, 90.0, "Uncurl middle finger slightly", "Curl middle finger into fist"),
        "ring_pip": (30.0, 90.0, "Uncurl ring finger slightly", "Curl ring finger into fist"),
        "pinky_pip": (30.0, 90.0, "Uncurl pinky finger slightly", "Curl pinky finger into fist"),
    },
    "U": {
        "index_pip": (145.0, 180.0, "Extend index finger straight up", "Keep index finger extended"),
        "middle_pip": (145.0, 180.0, "Extend middle finger straight up", "Keep middle finger extended"),
        "index_middle": (0.0, 25.0, "Hold index and middle fingers close together", "Bring fingers closer together"),
        "ring_pip": (30.0, 95.0, "Uncurl ring finger slightly", "Curl ring finger into palm"),
        "pinky_pip": (30.0, 95.0, "Uncurl pinky finger slightly", "Curl pinky finger into palm"),
    },
    "V": {
        "index_pip": (145.0, 180.0, "Extend index finger straight up", "Keep index finger extended"),
        "middle_pip": (145.0, 180.0, "Extend middle finger straight up", "Keep middle finger extended"),
        "index_middle": (28.0, 75.0, "Spread index and middle finger into a 'V'", "Bring fingers slightly closer"),
        "ring_pip": (30.0, 95.0, "Uncurl ring finger slightly", "Curl ring finger into palm"),
        "pinky_pip": (30.0, 95.0, "Uncurl pinky finger slightly", "Curl pinky finger into palm"),
    },
    "W": {
        "index_pip": (145.0, 180.0, "Extend index finger straight up", "Keep index finger extended"),
        "middle_pip": (145.0, 180.0, "Extend middle finger straight up", "Keep middle finger extended"),
        "ring_pip": (145.0, 180.0, "Extend ring finger straight up", "Keep ring finger extended"),
        "pinky_pip": (30.0, 95.0, "Uncurl pinky finger slightly", "Tuck pinky finger with thumb"),
    },
    "X": {
        "index_pip": (75.0, 125.0, "Straighten index finger slightly", "Hook index finger into a curved 'X' bend"),
        "middle_pip": (30.0, 95.0, "Uncurl middle finger slightly", "Curl middle finger into fist"),
        "ring_pip": (30.0, 95.0, "Uncurl ring finger slightly", "Curl ring finger into fist"),
        "pinky_pip": (30.0, 95.0, "Uncurl pinky finger slightly", "Curl pinky finger into fist"),
    },
    "Y": {
        "pinky_pip": (145.0, 180.0, "Extend pinky finger out wide", "Keep pinky finger fully extended"),
        "thumb_index": (55.0, 110.0, "Extend thumb out wide from palm", "Keep thumb fully extended"),
        "index_pip": (30.0, 95.0, "Uncurl index finger slightly", "Curl index finger into palm"),
        "middle_pip": (30.0, 95.0, "Uncurl middle finger slightly", "Curl middle finger into palm"),
        "ring_pip": (30.0, 95.0, "Uncurl ring finger slightly", "Curl ring finger into palm"),
    },
    "Z": {
        "index_pip": (145.0, 180.0, "Extend index finger to trace 'Z' in air", "Keep index finger straight while tracing"),
        "middle_pip": (30.0, 95.0, "Uncurl middle finger slightly", "Curl middle finger into fist"),
        "ring_pip": (30.0, 95.0, "Uncurl ring finger slightly", "Curl ring finger into fist"),
        "pinky_pip": (30.0, 95.0, "Uncurl pinky finger slightly", "Curl pinky finger into fist"),
    },
    # Dynamic Words (10 target words)
    "HELLO": {
        "index_pip": (140.0, 180.0, "Straighten fingers for open palm wave near temple", "Keep palm flat"),
        "middle_pip": (140.0, 180.0, "Straighten middle finger for hello wave", "Keep fingers straight"),
        "ring_pip": (140.0, 180.0, "Straighten ring finger for hello wave", "Keep fingers straight"),
        "pinky_pip": (140.0, 180.0, "Straighten pinky finger for hello wave", "Keep fingers straight"),
    },
    "THANK YOU": {
        "index_pip": (140.0, 180.0, "Extend fingertips to touch chin", "Move open hand from chin forward"),
        "middle_pip": (140.0, 180.0, "Extend middle finger", "Keep fingers together"),
        "ring_pip": (140.0, 180.0, "Extend ring finger", "Keep fingers together"),
    },
    "HELP": {
        "thumb_ip": (130.0, 180.0, "Raise thumb upright on fist for 'Help'", "Keep thumb pointed up on open palm"),
        "index_pip": (30.0, 95.0, "Keep non-thumb fingers in a fist on flat palm", "Curl fingers onto non-dominant palm"),
    },
    "PLEASE": {
        "index_pip": (140.0, 180.0, "Flatten palm against chest", "Keep palm flat in circular motion"),
        "middle_pip": (140.0, 180.0, "Flatten middle finger", "Keep palm flat in circular motion"),
        "ring_pip": (140.0, 180.0, "Flatten ring finger", "Keep palm flat in circular motion"),
    },
    "SORRY": {
        "index_pip": (30.0, 90.0, "Form an 'S' fist on chest", "Curl fingers into an 'S' fist"),
        "middle_pip": (30.0, 90.0, "Form an 'S' fist on chest", "Curl fingers into an 'S' fist"),
        "ring_pip": (30.0, 90.0, "Form an 'S' fist on chest", "Curl fingers into an 'S' fist"),
    },
    "WATER": {
        "index_pip": (140.0, 180.0, "Form a 'W' shape and tap chin with index finger", "Keep 'W' fingers straight"),
        "middle_pip": (140.0, 180.0, "Keep middle finger extended for 'W'", "Keep middle finger straight"),
        "ring_pip": (140.0, 180.0, "Keep ring finger extended for 'W'", "Keep ring finger straight"),
    },
    "LOVE": {
        "index_pip": (30.0, 95.0, "Cross arms as fists over chest", "Keep fists crossed tightly"),
        "middle_pip": (30.0, 95.0, "Cross arms as fists over chest", "Keep fists crossed tightly"),
    },
    "YES": {
        "index_pip": (30.0, 90.0, "Hold 'S' fist while nodding wrist up and down", "Curl fingers into an 'S' fist"),
        "middle_pip": (30.0, 90.0, "Hold 'S' fist while nodding wrist up and down", "Curl fingers into an 'S' fist"),
    },
    "NO": {
        "index_pip": (70.0, 130.0, "Snap index finger down onto thumb", "Close index and middle finger onto thumb tip"),
        "middle_pip": (70.0, 130.0, "Snap middle finger down onto thumb", "Close index and middle finger onto thumb tip"),
    },
    "FAMILY": {
        "index_pip": (60.0, 120.0, "Form 'F' hand shapes with both hands", "Touch index tip to thumb tip"),
        "middle_pip": (140.0, 180.0, "Extend remaining 3 fingers for 'F' shape", "Keep remaining fingers extended"),
    }
}


def evaluate_hand_frame(
    hand_landmarks: List[Dict[str, float]], 
    pose_landmarks: Optional[List[Dict[str, float]]] = None,
    target_sign: str = "A"
) -> Tuple[bool, List[str]]:
    """
    Evaluates a single hand frame against joint range rules for the target sign.
    Returns:
        bool: True if the frame matches all rules, False otherwise.
        List[str]: Feedback text prompts for corrective actions.
    """
    if not hand_landmarks:
        return False, ["No hand detected in camera frame"]

    sign_key = str(target_sign).upper().strip()
    target_rules = SIGN_RULES.get(sign_key)
    
    # Fallback default rule if target sign is not found in lookup
    if not target_rules:
        target_rules = SIGN_RULES["A"]

    feedback = []
    landmarks = np.array([[lm['x'], lm['y'], lm['z']] for lm in hand_landmarks], dtype=np.float64)
    
    joint_angles = calculate_finger_angles(landmarks)
    
    # Evaluate joint angle rules for target sign
    for angle_key, rule_tuple in target_rules.items():
        if angle_key in joint_angles:
            min_deg, max_deg, low_hint, high_hint = rule_tuple
            val = joint_angles[angle_key]
            if not (min_deg <= val <= max_deg):
                if val < min_deg:
                    feedback.append(low_hint)
                elif val > max_deg:
                    feedback.append(high_hint)
                
    # Evaluate Pose & Distance Safeguards
    if pose_landmarks and len(pose_landmarks) > 12:
        shoulder_l = np.array([pose_landmarks[11]['x'], pose_landmarks[11]['y'], pose_landmarks[11]['z']])
        shoulder_r = np.array([pose_landmarks[12]['x'], pose_landmarks[12]['y'], pose_landmarks[12]['z']])
        shoulder_mid = (shoulder_l + shoulder_r) / 2.0
        shoulder_width = np.linalg.norm(shoulder_l - shoulder_r)
        
        wrist = landmarks[0]
        if shoulder_width > 0:
            vertical_dist = wrist[1] - shoulder_mid[1]
            if vertical_dist > 0.45 * shoulder_width:
                feedback.append("Move hand higher toward chest level")
            
        hand_scale = np.linalg.norm(landmarks[0] - landmarks[5])
        if hand_scale < 0.05:
            feedback.append("Move hand closer to the camera")
        elif hand_scale > 0.28:
            feedback.append("Move hand further away from the camera")
            
    is_correct = len(feedback) == 0
    return is_correct, feedback
