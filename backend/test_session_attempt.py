import unittest
from backend.app.api.session import submit_attempt
from backend.app.schemas.attempt import AttemptSubmissionRequest


class TestSessionAttemptAPI(unittest.TestCase):

    def test_submit_attempt_function(self):
        payload = AttemptSubmissionRequest(
            student="TestLearner",
            expected_gesture="A",
            predicted_gesture="A",
            confidence=0.95,
            inference_time_ms=12.5,
            model_version="v1.0"
        )
        response = submit_attempt(payload)
        self.assertEqual(response.status, "ASSESSED")
        self.assertEqual(response.expected_gesture, "A")
        self.assertEqual(response.predicted_gesture, "A")
        self.assertTrue(response.correct)
        self.assertAlmostEqual(response.confidence, 0.95)

    def test_submit_incorrect_attempt(self):
        payload = AttemptSubmissionRequest(
            student="TestLearner",
            expected_gesture="A",
            predicted_gesture="B",
            confidence=0.82,
            inference_time_ms=14.0,
            model_version="v1.0"
        )
        response = submit_attempt(payload)
        self.assertFalse(response.correct)


if __name__ == "__main__":
    unittest.main()
