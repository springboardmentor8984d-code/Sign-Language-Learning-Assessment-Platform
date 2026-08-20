import cv2

from backend.app.ai.hand_tracking.hand_detector import (
    HandDetector
)

from backend.app.ai.hand_tracking.landmark_extractor import (
    extract_landmarks
)


def main():

    print("\nStarting Hand Tracking Test")
    print("-" * 50)

    detector = HandDetector()

    camera = cv2.VideoCapture(0)

    if not camera.isOpened():

        print(
            "Failed to open webcam."
        )

        return

    print(
        "\nWebcam Started"
    )

    print(
        "Show your right hand."
    )

    print(
        "Press Q to quit."
    )

    while True:

        success, frame = camera.read()

        if not success:

            print(
                "Failed to capture frame."
            )

            break

        # Mirror view
        frame = cv2.flip(

            frame,

            1

        )

        # Process frame
        results = detector.process(

            frame

        )

        # Extract landmarks
        landmarks = extract_landmarks(

            results

        )

        # Draw landmarks
        frame = detector.draw(

            frame,

            results

        )

        # -------------------------------------
        # Display Detection Status
        # -------------------------------------

        if len(landmarks) == 1:

            status = (

                "HAND DETECTED"

            )

            landmark_count = len(

                landmarks[0]

            )

            cv2.putText(

                frame,

                status,

                (20, 50),

                cv2.FONT_HERSHEY_SIMPLEX,

                1,

                (0, 255, 0),

                2

            )

            cv2.putText(

                frame,

                f"Landmarks: {landmark_count}",

                (20, 90),

                cv2.FONT_HERSHEY_SIMPLEX,

                0.8,

                (0, 255, 0),

                2

            )

        else:

            status = (

                "NO HAND DETECTED"

            )

            cv2.putText(

                frame,

                status,

                (20, 50),

                cv2.FONT_HERSHEY_SIMPLEX,

                1,

                (0, 0, 255),

                2

            )

        # -------------------------------------
        # Show Frame
        # -------------------------------------

        cv2.imshow(

            "Hand Tracking Test",

            frame

        )

        key = cv2.waitKey(1) & 0xFF

        if key == ord("q"):

            break

    camera.release()

    detector.close()

    cv2.destroyAllWindows()

    print(

        "\nHand Tracking Test Completed"

    )


if __name__ == "__main__":

    main()