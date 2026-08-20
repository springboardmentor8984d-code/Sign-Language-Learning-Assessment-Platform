from backend.app.ai.engine.inference_logger import InferenceLogger

logger = InferenceLogger()

logger.log(

    gesture="A",

    confidence=0.98,

    model_version="1.0.0",

    inference_time_ms=2.75

)