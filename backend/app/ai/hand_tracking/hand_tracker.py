import cv2
import mediapipe as mp


class HandTracker:
    def __init__(self, max_hands: int = 2, detection_confidence: float = 0.7,
                 tracking_confidence: float = 0.5):
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
        self.hands = self.mp_hands.Hands(
            static_image_mode=False, max_num_hands=max_hands,
            min_detection_confidence=detection_confidence,
            min_tracking_confidence=tracking_confidence,
        )

    def process(self, frame):
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        return self.hands.process(rgb_frame)

    def draw_landmarks(self, frame, results):
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                self.mp_drawing.draw_landmarks(
                    frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS,
                    self.mp_drawing_styles.get_default_hand_landmarks_style(),
                    self.mp_drawing_styles.get_default_hand_connections_style(),
                )
        return frame

    def count_hands(self, results) -> int:
        return len(results.multi_hand_landmarks) if results.multi_hand_landmarks else 0

    def get_landmark_data(self, results, frame_shape):
        height, width = frame_shape[0], frame_shape[1]
        hands_data = []
        if results.multi_hand_landmarks:
            for hand_index, hand_landmarks in enumerate(results.multi_hand_landmarks):
                landmarks = []
                for landmark_id, lm in enumerate(hand_landmarks.landmark):
                    landmarks.append({
                        "id": landmark_id, "x": round(lm.x * width, 2),
                        "y": round(lm.y * height, 2), "z": round(lm.z, 4),
                    })
                hands_data.append({"hand": hand_index + 1, "landmarks": landmarks})
        return hands_data

    def close(self):
        self.hands.close()
