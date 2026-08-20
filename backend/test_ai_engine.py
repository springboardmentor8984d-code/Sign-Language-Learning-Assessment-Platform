import cv2

from backend.app.ai.engine.ai_engine import AIEngine


def main():

    image_paths = [

        r"D:\SignLanguageProject\datasets\asl_alphabet\asl_alphabet_train\A\A1020.jpg",

        r"D:\SignLanguageProject\datasets\asl_alphabet\asl_alphabet_train\A\A1021.jpg",

        r"D:\SignLanguageProject\datasets\asl_alphabet\asl_alphabet_train\A\A1022.jpg",

        r"D:\SignLanguageProject\datasets\asl_alphabet\asl_alphabet_train\A\A1023.jpg",

        r"D:\SignLanguageProject\datasets\asl_alphabet\asl_alphabet_train\A\A1024.jpg"

    ]

    print("\nLoading AI Model...")
    print("-" * 50)

    engine = AIEngine()

    for image_path in image_paths:

        print("\n" + "=" * 60)

        print(f"Testing Image: {image_path}")

        print("=" * 60)

        image = cv2.imread(image_path)

        if image is None:

            print("Failed to load image.")

            continue

        print("Image Loaded Successfully")

        result = engine.predict(image)

        print("\nPrediction Result")

        print("-" * 50)

        print(f"Gesture        : {result.gesture}")

        print(f"Confidence     : {result.confidence:.4f}")

        print(f"Model Version  : {result.model_version}")

        print(
            f"Inference Time : "
            f"{result.inference_time_ms:.2f} ms"
        )

    engine.hand_detector.close()


if __name__ == "__main__":

    main()