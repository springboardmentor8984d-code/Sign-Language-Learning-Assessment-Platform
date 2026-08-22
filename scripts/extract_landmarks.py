import cv2
import mediapipe as mp

# Initialize MediaPipe Hands for static images
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(
    static_image_mode=True, 
    max_num_hands=1, 
    min_detection_confidence=0.5
)

def process_image(image_path):
    """
    Reads an image, detects a hand, and returns a flat list of 63 coordinates.
    Returns None if no hand is detected or the image fails to load.
    """
    img = cv2.imread(str(image_path))
    if img is None:
        return None

    # MediaPipe requires RGB format
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    results = hands.process(img_rgb)

    if not results.multi_hand_landmarks:
        return None

    # Flatten the 21 landmarks into a single 63-value array (x, y, z)
    landmarks_flat = []
    for hand_landmarks in results.multi_hand_landmarks:
        for lm in hand_landmarks.landmark:
            landmarks_flat.extend([lm.x, lm.y, lm.z])
            
    return landmarks_flat