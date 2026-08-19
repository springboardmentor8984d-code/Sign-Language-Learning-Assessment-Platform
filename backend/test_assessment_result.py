from backend.app.ai.assessment.assessment_result import AssessmentResult


result = AssessmentResult(

    expected_gesture="A",

    predicted_gesture="A",

    correct=True,

    confidence=0.98,

    score=98,

    feedback="Excellent",

    model_version="1.0.0",

    inference_time_ms=25.5

)

print(result)