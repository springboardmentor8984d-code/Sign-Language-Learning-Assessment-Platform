import cv2
import os

from backend.app.ai.hand_tracking.hand_detector import HandDetector
from backend.app.ai.engine.feature_preprocessor import FeaturePreprocessor
from backend.app.ai.engine.prediction_service import PredictionService


def main():

    dataset_folder = (
        r"D:\SignLanguageProject\datasets\asl_alphabet"
        r"\asl_alphabet_train\V"
    )

    print("\nSearching for V dataset image...")
    print("-" * 50)

    if not os.path.exists(dataset_folder):

        print(
            "Dataset folder not found:"
        )

        print(
            dataset_folder
        )

        return

    image_files = [

        file

        for file in os.listdir(
            dataset_folder
        )

        if file.lower().endswith(

            (".jpg", ".jpeg", ".png")

        )

    ]

    print(
        f"Images found: {len(image_files)}"
    )

    detector = HandDetector()

    preprocessor = FeaturePreprocessor()

    prediction_service = PredictionService()

    detected_image = None

    detected_results = None

    detected_filename = None

    # -----------------------------------------
    # Search Images Until Hand Is Detected
    # -----------------------------------------

    for filename in image_files:

        image_path = os.path.join(

            dataset_folder,

            filename

        )

        image = cv2.imread(

            image_path

        )

        if image is None:

            continue

        results = detector.process(

            image

        )

        if results.multi_hand_landmarks:

            if len(

                results.multi_hand_landmarks

            ) == 1:

                detected_image = image

                detected_results = results

                detected_filename = filename

                break

    # -----------------------------------------
    # No Image Found
    # -----------------------------------------

    if detected_image is None:

        print(

            "\nNo image with a detectable hand was found."

        )

        return

    print(

        "\nHand Detected Successfully"

    )

    print(

        f"Image Used: {detected_filename}"

    )

    # -----------------------------------------
    # Extract Landmarks
    # -----------------------------------------

    hand = (

        detected_results.multi_hand_landmarks[0]

    )

    landmarks = []

    for landmark in hand.landmark:

        landmarks.append(

            [

                landmark.x,

                landmark.y,

                landmark.z

            ]

        )

    # -----------------------------------------
    # Preprocess Features
    # -----------------------------------------

    feature_vector = (

        preprocessor.preprocess(

            landmarks

        )

    )

    print(

        f"Feature Vector Length: "

        f"{len(feature_vector)}"

    )

    # -----------------------------------------
    # Predict
    # -----------------------------------------

    result = prediction_service.predict(

        feature_vector

    )

    print(

        "\nPrediction Result"

    )

    print(

        "-" * 50

    )

    print(

        f"Expected Gesture : V"

    )

    print(

        f"Predicted Gesture: "

        f"{result['gesture']}"

    )

    print(

        f"Confidence       : "

        f"{result['confidence']:.4f}"

    )

    # -----------------------------------------
    # Draw Landmarks
    # -----------------------------------------

    detector.draw(

        detected_image,

        detected_results

    )

    cv2.putText(

        detected_image,

        f"Expected: V",

        (20, 40),

        cv2.FONT_HERSHEY_SIMPLEX,

        1,

        (0, 255, 0),

        2

    )

    cv2.putText(

        detected_image,

        f"Prediction: {result['gesture']}",

        (20, 80),

        cv2.FONT_HERSHEY_SIMPLEX,

        0.8,

        (255, 255, 255),

        2

    )

    cv2.imshow(

        "V Dataset Test",

        detected_image

    )

    cv2.waitKey(0)

    cv2.destroyAllWindows()


if __name__ == "__main__":

    main()