from backend.app.ai.engine.prediction_result import PredictionResult

result = PredictionResult(
    gesture="A",
    confidence=0.98,
    model_version="1.0.0",
    inference_time_ms=3.25
)

print(result)