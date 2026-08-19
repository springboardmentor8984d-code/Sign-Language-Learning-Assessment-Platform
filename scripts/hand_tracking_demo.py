import cv2
import sys
import os

# Add project root to Python path
project_root = os.path.abspath(
    os.path.join(
        os.path.dirname(__file__),
        ".."
    )
)

sys.path.insert(0, project_root)

from backend.app.ai.utils.camera import *
from backend.app.ai.utils.fps import *
from backend.app.ai.hand_tracking.hand_detector import *
from backend.app.ai.utils.json_writer import save_landmarks
from backend.app.ai.utils.distance import calculate_distance
from backend.app.ai.hand_tracking.landmark_extractor import extract_landmarks


# Initialize camera
cap = initialize_camera()

# Initialize hand detector
detector = HandDetector()

while True:

    # Read frame
    success, frame = read_frame(cap)

    if not success:
        break

    # Detect hands
    results = detector.process(frame)

    # Draw landmarks
    hands = detector.draw(frame, results)

    # Extract landmark coordinates
    landmarks = extract_landmarks(results)

    # Initialize distance
    distance = None

    # If hand is detected
    if landmarks:

        # Calculate distance between Thumb Tip (4) and Index Tip (8)
        thumb_tip = landmarks[0][4]
        index_tip = landmarks[0][8]

        distance = calculate_distance(
            thumb_tip,
            index_tip
        )

        # Print landmarks
        for hand_number, hand in enumerate(landmarks):

            print("\n" + "=" * 45)
            print(f"Hand {hand_number + 1}")
            print("=" * 45)

            for landmark in hand:

                print(
                    f"Landmark {landmark['id']:2d} : "
                    f"x = {landmark['x']:.4f}   "
                    f"y = {landmark['y']:.4f}   "
                    f"z = {landmark['z']:.4f}"
                )

    # Calculate FPS
    fps = calculate_fps()

    # Display FPS
    cv2.putText(
        frame,
        f"FPS : {fps}",
        (10, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 255, 0),
        2
    )

    # Display Hand Count
    if hands > 0:

        cv2.putText(
            frame,
            f"Hands : {hands}",
            (10, 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2
        )

    else:

        cv2.putText(
            frame,
            "No Hand Detected",
            (10, 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 0, 255),
            2
        )

    # Display Distance
    if distance is not None:

        cv2.putText(
            frame,
            f"Thumb-Index Distance : {distance:.3f}",
            (10, 110),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (255, 255, 0),
            2
        )

    # Show webcam
    cv2.imshow("Hand Tracking", frame)

    # Keyboard controls
    key = cv2.waitKey(1) & 0xFF

    # Save landmarks
    if key == ord('s'):

        print("S key pressed!")

        if landmarks:

            print("Saving landmarks...")
            save_landmarks(landmarks)

        else:

            print("No hand detected. Nothing to save.")

    # Quit
    elif key == ord('q'):
        break

# Release camera
release_camera(cap)