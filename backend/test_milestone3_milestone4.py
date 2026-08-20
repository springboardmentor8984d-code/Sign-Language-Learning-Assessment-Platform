import unittest
import os
from backend.app.ai.learning.feedback_engine import FeedbackEngine
from backend.app.ai.learning.assessment_engine import AssessmentEngine
from backend.app.ai.learning.learner_state_manager import LearnerStateManager
from backend.app.ai.learning.recommendation_engine import RecommendationEngine
from backend.app.services.report_export_service import ReportExportService


class TestMilestone3Milestone4(unittest.TestCase):

    def setUp(self):
        self.feedback_engine = FeedbackEngine()
        self.assessment_engine = AssessmentEngine()
        self.state_manager = LearnerStateManager()
        self.recommendation_engine = RecommendationEngine()
        self.export_service = ReportExportService()

    def test_feedback_engine_validation_failure(self):
        fb = self.feedback_engine.generate_feedback(validation_status="NO_HAND")
        self.assertEqual(fb["severity"], "warning")
        self.assertIn("No hand detected", fb["message"])

    def test_feedback_engine_correct_gesture(self):
        fb = self.feedback_engine.generate_feedback(
            validation_status="VALID",
            confidence=0.90,
            is_correct=True,
            gesture_stability=0.95,
            expected_gesture="A",
            predicted_gesture="A"
        )
        self.assertEqual(fb["severity"], "success")
        self.assertIn("Excellent!", fb["message"])

    def test_assessment_engine_overall_score(self):
        class StubResult:
            gesture = "A"
            confidence = 0.90
            model_version = "v1.0"
            inference_time_ms = 120.0

        eval_res = self.assessment_engine.evaluate(
            expected_gesture="A",
            prediction_result=StubResult(),
            gesture_stability=0.95,
            unstable_frames=0
        )
        self.assertTrue(eval_res["correct"])
        self.assertGreater(eval_res["overall_score"], 80.0)

    def test_learner_state_manager(self):
        mock_attempts = [
            {"expected_gesture": "A", "correct": True, "confidence": 0.90},
            {"expected_gesture": "A", "correct": True, "confidence": 0.88},
            {"expected_gesture": "A", "correct": True, "confidence": 0.92},
            {"expected_gesture": "B", "correct": False, "confidence": 0.50},
        ]
        states = self.state_manager.calculate_states(mock_attempts)
        self.assertIn("A", states)
        self.assertEqual(states["A"]["state"], "MASTERED")
        self.assertEqual(states["B"]["state"], "LEARNING")

    def test_recommendation_engine(self):
        mock_attempts = [
            {"expected_gesture": "A", "correct": True, "confidence": 0.90},
            {"expected_gesture": "M", "correct": False, "confidence": 0.40},
            {"expected_gesture": "M", "correct": False, "confidence": 0.45},
            {"expected_gesture": "M", "correct": False, "confidence": 0.50},
        ]
        recs = self.recommendation_engine.generate_recommendations(mock_attempts, limit=5)
        self.assertIn("next_recommended_alphabet", recs)
        self.assertGreater(len(recs["recommendations"]), 0)

    def test_report_export_pdf_and_excel(self):
        mock_report_data = {
            "student": "Learner",
            "total_attempts": 10,
            "accuracy": 80.0,
            "average_confidence": 0.85,
            "average_inference_time_ms": 150.0,
            "alphabet_performance": {
                "A": {"attempts": 5, "correct": 5, "accuracy": 100.0},
                "B": {"attempts": 5, "correct": 3, "accuracy": 60.0}
            }
        }
        pdf_bytes = self.export_service.generate_pdf_report("Learner", mock_report_data)
        excel_bytes = self.export_service.generate_excel_report("Learner", mock_report_data)

        self.assertGreater(len(pdf_bytes), 100)
        self.assertGreater(len(excel_bytes), 100)


if __name__ == "__main__":
    unittest.main()
