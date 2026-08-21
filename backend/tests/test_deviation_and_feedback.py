from app.ai.assessment import feedback_rules
from app.ai.assessment.deviation_analysis import Deviation, analyze_deviations


def _make_profile(feature_ranges: dict) -> dict:
    return {"sample_count": 100, "features": {
        name: {"median": (lo + hi) / 2, "std": (hi - lo) / 4, "p10": lo, "p90": hi}
        for name, (lo, hi) in feature_ranges.items()
    }}


def test_value_inside_range_is_not_a_deviation():
    profile = _make_profile({"index_mcp_angle": (10, 20)})
    deviations = analyze_deviations({"index_mcp_angle": 15}, profile)
    assert deviations == []


def test_value_far_outside_range_is_a_deviation():
    profile = _make_profile({"index_mcp_angle": (10, 20)})
    deviations = analyze_deviations({"index_mcp_angle": 100}, profile)
    assert len(deviations) == 1
    assert deviations[0].direction == "above_range"
    assert deviations[0].severity > 0


def test_value_slightly_outside_range_may_not_clear_the_evidence_bar():
    """A value just barely past p90 should not be reported - not enough evidence (Phase 9)."""
    profile = _make_profile({"index_mcp_angle": (10, 20)})
    deviations = analyze_deviations({"index_mcp_angle": 20.1}, profile)
    assert deviations == []


def test_deviations_sorted_by_severity_descending():
    profile = _make_profile({"index_mcp_angle": (10, 20), "middle_mcp_angle": (10, 20)})
    deviations = analyze_deviations({"index_mcp_angle": 200, "middle_mcp_angle": 30}, profile)
    assert len(deviations) == 2
    assert deviations[0].severity >= deviations[1].severity
    assert deviations[0].feature == "index_mcp_angle"  # the more extreme one first


def test_missing_reference_feature_is_skipped_not_crashed():
    profile = _make_profile({"index_mcp_angle": (10, 20)})
    deviations = analyze_deviations({"index_mcp_angle": 15, "some_unknown_feature": 999}, profile)
    assert deviations == []


def test_empty_inputs_return_empty_list():
    assert analyze_deviations({}, {"features": {}}) == []
    assert analyze_deviations({"a": 1}, None) == []
    assert analyze_deviations(None, {"features": {}}) == []


def test_severity_capped_at_one():
    profile = _make_profile({"index_mcp_angle": (10, 20)})
    deviations = analyze_deviations({"index_mcp_angle": 100000}, profile)
    assert deviations[0].severity <= 1.0


# ---------------------------------------------------------------- #
# Feedback rules
# ---------------------------------------------------------------- #

def test_build_feedback_empty_deviations_has_no_primary():
    result = feedback_rules.build_feedback([])
    assert result["primary"] is None
    assert result["secondary"] == []


def test_build_feedback_caps_secondary_at_two():
    deviations = [
        Deviation(feature=f"{finger}_mcp_angle", finger=finger, direction="below_range", severity=0.9 - i * 0.1,
                   live_value=1, reference_median=2, reference_range=(0, 3))
        for i, finger in enumerate(["thumb", "index", "middle", "ring", "pinky"])
    ]
    result = feedback_rules.build_feedback(deviations)
    assert result["primary"] is not None
    assert len(result["secondary"]) <= 2  # Phase 11: max ~3 total (1 primary + 2 secondary)


def test_build_feedback_deduplicates_by_category():
    deviations = [
        Deviation(feature="index_mcp_angle", finger="index", direction="below_range", severity=0.9,
                   live_value=1, reference_median=2, reference_range=(0, 3)),
        Deviation(feature="index_dip_angle", finger="index", direction="below_range", severity=0.5,
                   live_value=1, reference_median=2, reference_range=(0, 3)),
    ]
    result = feedback_rules.build_feedback(deviations)
    # Both deviations are the same finger/category - only the highest-severity one should surface.
    assert result["secondary"] == []


def test_deviation_to_feedback_never_says_wrong_gesture():
    d = Deviation(feature="index_mcp_angle", finger="index", direction="below_range", severity=0.9,
                  live_value=1, reference_median=2, reference_range=(0, 3))
    _, message = feedback_rules.deviation_to_feedback(d)
    assert "wrong" not in message.lower()
    assert len(message) > 5  # not a vague one-word message
