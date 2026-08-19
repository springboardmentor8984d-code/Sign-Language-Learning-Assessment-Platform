from backend.app.ai.preprocessing.extract_landmarks import LandmarkExtractor

extractor = LandmarkExtractor()

landmarks = extractor.extract(
    r"D:\SignLanguageProject\datasets\asl_alphabet\asl_alphabet_train\A\A1.jpg"
)

if landmarks:

    print(len(landmarks))
    print(landmarks[:6])

else:

    print("No hand detected")