from backend.app.ai.engine.prediction_service import PredictionService

import pandas as pd
import os

DATASET = os.path.join(
    "backend",
    "app",
    "ai",
    "data",
    "test.csv"
)

df = pd.read_csv(DATASET)

sample = df.iloc[[0]]

actual = sample["label"].iloc[0]

features = sample.drop(
    columns=["label"]
)

service = PredictionService()

result = service.predict(features)

print("\nActual Gesture    :", actual)
print("Predicted Gesture :", result["gesture"])
print("Confidence        :", result["confidence"])
print("Model Version     :", result["model_version"])