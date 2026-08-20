import cv2

from backend.app.ai.assessment.assessment_service import AssessmentService


IMAGE_PATH = r"D:\SignLanguageProject\datasets\asl_alphabet\asl_alphabet_train\A\A2.jpg"


frame = cv2.imread(IMAGE_PATH)

service = AssessmentService()

result = service.assess(

    frame,

    expected_gesture="A"

)

print("\nAssessment Result")
print("-" * 50)

print(result)