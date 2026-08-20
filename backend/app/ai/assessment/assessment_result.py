from dataclasses import dataclass


@dataclass
class AssessmentResult:

    expected_gesture: str

    predicted_gesture: str

    correct: bool

    confidence: float

    score: int

    feedback: str

    model_version: str

    inference_time_ms: float