import cv2

from backend.app.ai.hand_tracking.hand_detector import HandDetector

def main():

    detector = HandDetector()

    camera = cv2.VideoCapture(0)

    if not camera.isOpened():

        print("Failed to open webcam.")

        return

    print("\nWebcam Hand Detection Test")
    print("-" * 50)
    print("Show your right hand.")
    print("Press Q to quit.")

    while True:

        success, frame = camera.read()

        if not success:

            print("Failed to capture frame.")

            break

        # Mirror view
        frame = cv2.flip(
            frame,
            1
        )

        # Detect hand
        results = detector.process(
            frame
        )

        # Draw landmarks
        hand_count = detector.draw(
            frame,
            results
        )

        # Display count
        cv2.putText(
            frame,
            f"Hands Detected: {hand_count}",
            (20, 50),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 0),
            2
        )

        cv2.imshow(
            "Webcam Hand Detection Test",
            frame
        )

        key = cv2.waitKey(1) & 0xFF

        if key == ord("q"):

            break

    camera.release()

    cv2.destroyAllWindows()


if __name__ == "__main__":

    main()