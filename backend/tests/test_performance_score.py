"""
test_performance_score.py
----------------------------
Sprint 6 / Phase 35: an EXACT, deterministic test of the SRS weighted
performance formula - the specific numbers from the sprint brief.

    Gesture Accuracy       = 80   (40%)
    Assessment Performance = 70   (25%)
    Lesson Completion      = 60   (15%)
    Practice Consistency   = 50   (10%)
    Skill Improvement      = 40   (10%)

    Expected = 0.40*80 + 0.25*70 + 0.15*60 + 0.10*50 + 0.10*40
             = 32 + 17.5 + 9 + 5 + 4 = 67.5
"""

from app.analytics import constants as C
from app.analytics.performance_score import weighted_sum


def test_exact_srs_formula():
    components = {
        "gesture_accuracy": 80,
        "assessment_performance": 70,
        "lesson_completion": 60,
        "practice_consistency": 50,
        "skill_improvement_rate": 40,
    }
    assert weighted_sum(components) == 67.5


def test_weights_match_srs_specification_exactly():
    assert C.PERFORMANCE_WEIGHTS == {
        "gesture_accuracy": 0.40,
        "assessment_performance": 0.25,
        "lesson_completion": 0.15,
        "practice_consistency": 0.10,
        "skill_improvement_rate": 0.10,
    }


def test_score_always_within_0_100_even_with_extreme_inputs():
    assert weighted_sum({k: 0 for k in C.PERFORMANCE_WEIGHTS}) == 0.0
    assert weighted_sum({k: 100 for k in C.PERFORMANCE_WEIGHTS}) == 100.0
    # Defensive clamp even if a component somehow exceeded the 0-100 contract.
    assert weighted_sum({k: 150 for k in C.PERFORMANCE_WEIGHTS}) == 100.0
    assert weighted_sum({k: -50 for k in C.PERFORMANCE_WEIGHTS}) == 0.0
