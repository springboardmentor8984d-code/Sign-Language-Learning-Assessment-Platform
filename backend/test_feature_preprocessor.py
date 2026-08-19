from backend.app.ai.engine.feature_preprocessor import FeaturePreprocessor

# Create dummy landmarks
landmarks = []

for i in range(21):

    landmarks.append(
        (
            i * 0.01,
            i * 0.02,
            i * 0.03
        )
    )

preprocessor = FeaturePreprocessor()

features = preprocessor.preprocess(
    landmarks
)

print("Feature Vector Length :", len(features))

print(features[:12])