import pandas as pd
import pytest
from pathlib import Path

from app.ai.assessment import assessment_engine

_TRAIN_CSV = Path(__file__).resolve().parents[2] / "reports" / "train.csv"


def _real_landmarks_for(sign: str) -> list[float]:
    df = pd.read_csv(_TRAIN_CSV)
    feature_cols = [c for c in df.columns if c != "label"]
    row = df[df["label"] == sign].iloc[0]
    return row[feature_cols].tolist()


# ---------------------------------------------------------------- #
# Phase 12: state priority - invalid input always wins over geometry analysis
# ---------------------------------------------------------------- #

@pytest.mark.parametrize("frame_status,expected_state", [
    ("no_person", "NO_PERSON"),
    ("multiple_people", "MULTIPLE_PEOPLE"),
    ("no_hand", "NO_HAND"),
    ("partial_hand", "PARTIAL_HAND"),
    ("partial_body", "PARTIAL_HAND"),
])
def test_invalid_frame_status_takes_priority_over_everything(frame_status, expected_state):
    landmarks = _real_landmarks_for("A")
    result = assessment_engine.assess(
        expected_sign="A", predicted_sign="A", classification_confidence=0.95, landmarks=landmarks,
        frame_status=frame_status, stability_score_0_1=0.1,  # deliberately also unstable/low-confidence-ish
        model_version="v1", confidence_threshold=0.6,
    )
    assert result.state == expected_state
    # Phase 12's explicit requirement: NO_HAND must never also produce a finger-position correction.
    if expected_state in ("NO_PERSON", "MULTIPLE_PEOPLE", "NO_HAND", "PARTIAL_HAND"):
        assert result.feedback.secondary == []


def test_unstable_takes_priority_over_low_confidence_and_wrong_gesture():
    landmarks = _real_landmarks_for("A")
    result = assessment_engine.assess(
        expected_sign="A", predicted_sign="B", classification_confidence=0.3, landmarks=landmarks,
        frame_status="ok", stability_score_0_1=0.2,  # below the 0.5 unstable threshold
        model_version="v1", confidence_threshold=0.6,
    )
    assert result.state == "UNSTABLE"


def test_low_confidence_behavior():
    landmarks = _real_landmarks_for("A")
    result = assessment_engine.assess(
        expected_sign="A", predicted_sign="A", classification_confidence=0.3, landmarks=landmarks,
        frame_status="ok", stability_score_0_1=0.9, model_version="v1", confidence_threshold=0.6,
    )
    assert result.state == "LOW_CONFIDENCE"
    assert "unclear" in result.feedback.primary.lower()


def test_wrong_gesture_behavior_names_the_detected_letter():
    landmarks = _real_landmarks_for("A")
    result = assessment_engine.assess(
        expected_sign="B", predicted_sign="A", classification_confidence=0.9, landmarks=landmarks,
        frame_status="ok", stability_score_0_1=0.9, model_version="v1", confidence_threshold=0.6,
    )
    assert result.state == "WRONG_GESTURE"
    assert "A" in result.feedback.primary and "B" in result.feedback.primary


def test_correct_but_improvable_when_quality_is_moderate():
    """Force a moderate quality by comparing real A landmarks against a
    deliberately narrow synthetic profile that most real samples deviate from."""
    from app.ai.assessment import reference_profiles
    landmarks = _real_landmarks_for("A")

    original_get_profile = reference_profiles.get_profile
    reference_profiles.get_profile = lambda sign: {
        "sample_count": 10,
        "features": {"index_mcp_angle": {"median": 0, "std": 0.01, "p10": -0.01, "p90": 0.01}},
    }
    try:
        result = assessment_engine.assess(
            expected_sign="A", predicted_sign="A", classification_confidence=0.95, landmarks=landmarks,
            frame_status="ok", stability_score_0_1=0.95, model_version="v1", confidence_threshold=0.6,
        )
    finally:
        reference_profiles.get_profile = original_get_profile

    assert result.state == "CORRECT_BUT_IMPROVABLE"
    assert result.feedback.primary is not None


def test_correct_when_quality_is_high():
    landmarks = _real_landmarks_for("A")
    result = assessment_engine.assess(
        expected_sign="A", predicted_sign="A", classification_confidence=0.95, landmarks=landmarks,
        frame_status="ok", stability_score_0_1=0.95, model_version="v1", confidence_threshold=0.6,
    )
    assert result.state == "CORRECT"
    assert "good form" in result.feedback.primary.lower()
    assert result.feedback.secondary == []  # Phase 21: don't invent corrections when none are needed


def test_unknown_expected_sign_degrades_gracefully_no_crash():
    landmarks = _real_landmarks_for("A")
    result = assessment_engine.assess(
        expected_sign="not-a-real-sign", predicted_sign="A", classification_confidence=0.9, landmarks=landmarks,
        frame_status="ok", stability_score_0_1=0.9, model_version="v1", confidence_threshold=0.6,
    )
    assert result.reference_profile_version is not None or result.reference_profile_version is None  # doesn't crash
    assert 0 <= result.gesture_quality_score <= 100


def test_score_bounds_always_valid():
    landmarks = _real_landmarks_for("A")
    for conf, stability in [(0.0, 0.0), (1.0, 1.0), (0.5, 0.5)]:
        result = assessment_engine.assess(
            expected_sign="A", predicted_sign="A", classification_confidence=conf, landmarks=landmarks,
            frame_status="ok", stability_score_0_1=stability, model_version="v1", confidence_threshold=0.6,
        )
        assert 0 <= result.gesture_quality_score <= 100
        assert 0 <= result.overall_assessment_score <= 100
        assert 0 <= result.component_scores.finger_configuration_score <= 100
        assert 0 <= result.component_scores.shape_score <= 100


def test_no_landmarks_does_not_crash():
    result = assessment_engine.assess(
        expected_sign="A", predicted_sign=None, classification_confidence=None, landmarks=None,
        frame_status="no_hand", stability_score_0_1=0.0, model_version=None, confidence_threshold=0.6,
    )
    assert result.state == "NO_HAND"
    assert result.gesture_quality_score == 0.0


def test_assessment_result_serializes_to_dict():
    landmarks = _real_landmarks_for("A")
    result = assessment_engine.assess(
        expected_sign="A", predicted_sign="A", classification_confidence=0.9, landmarks=landmarks,
        frame_status="ok", stability_score_0_1=0.9, model_version="v1", confidence_threshold=0.6,
    )
    data = result.model_dump()
    assert data["state"] == "CORRECT"
    assert isinstance(data["component_scores"], dict)
    assert isinstance(data["detected_issues"], list)
    assert data["assessment_engine_version"] == assessment_engine.ENGINE_VERSION
