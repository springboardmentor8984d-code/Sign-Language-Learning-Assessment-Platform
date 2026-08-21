from app.analytics.needs_attention import compute_needs_attention


def _base_kwargs(**overrides):
    kwargs = dict(
        sign_metrics={}, trend_30d={"direction": "STABLE"}, consistency={"score": 80.0, "window_days": 30},
        error_patterns=[], confusions=[], days_since_last_practice=None,
    )
    kwargs.update(overrides)
    return kwargs


def test_no_signals_means_no_attention_needed():
    result = compute_needs_attention(**_base_kwargs())
    assert result["needs_attention"] is False
    assert result["reasons"] == []


def test_declining_trend_is_a_reason():
    result = compute_needs_attention(**_base_kwargs(trend_30d={"direction": "DECLINING", "recent_average_score": 40, "early_average_score": 70}))
    assert result["needs_attention"] is True
    assert any("declining" in r.lower() for r in result["reasons"])


def test_single_weak_sign_is_not_enough_two_or_more_is():
    one_weak = {"A": {"state": "WEAK", "attempts": 5, "average_gesture_quality": 70}}
    result = compute_needs_attention(**_base_kwargs(sign_metrics=one_weak))
    assert result["needs_attention"] is False  # one weak sign alone is normal early learning

    two_weak = {
        "A": {"state": "WEAK", "attempts": 5, "average_gesture_quality": 70},
        "B": {"state": "WEAK", "attempts": 5, "average_gesture_quality": 70},
    }
    result = compute_needs_attention(**_base_kwargs(sign_metrics=two_weak))
    assert result["needs_attention"] is True


def test_low_consistency_only_flagged_if_learner_has_practiced():
    """Real bug caught during Sprint 7 testing: a brand-new learner with
    zero attempts must never be flagged for 'low consistency' - that's
    absence of data, not inconsistency."""
    never_practiced = compute_needs_attention(**_base_kwargs(
        consistency={"score": 5.0, "window_days": 30}, days_since_last_practice=None,
    ))
    assert never_practiced["needs_attention"] is False

    has_practiced_but_inconsistent = compute_needs_attention(**_base_kwargs(
        consistency={"score": 5.0, "window_days": 30}, days_since_last_practice=1,
    ))
    assert has_practiced_but_inconsistent["needs_attention"] is True


def test_prolonged_inactivity_is_a_reason():
    result = compute_needs_attention(**_base_kwargs(days_since_last_practice=30))
    assert result["needs_attention"] is True
    assert any("30 days" in r for r in result["reasons"])


def test_recent_activity_is_not_flagged():
    result = compute_needs_attention(**_base_kwargs(days_since_last_practice=2))
    assert result["needs_attention"] is False


def test_recurring_error_pattern_above_threshold_is_a_reason():
    patterns = [{"error_type": "THUMB_POSITION", "count": 6, "trend": "stable", "affected_signs": ["A", "B"]}]
    result = compute_needs_attention(**_base_kwargs(error_patterns=patterns))
    assert result["needs_attention"] is True
    assert any("THUMB_POSITION" in r for r in result["reasons"])


def test_recurring_error_pattern_below_threshold_is_not_a_reason():
    patterns = [{"error_type": "THUMB_POSITION", "count": 1, "trend": "stable", "affected_signs": []}]
    result = compute_needs_attention(**_base_kwargs(error_patterns=patterns))
    assert result["needs_attention"] is False


def test_improving_error_pattern_is_not_flagged_even_if_frequent():
    patterns = [{"error_type": "THUMB_POSITION", "count": 10, "trend": "improving", "affected_signs": []}]
    result = compute_needs_attention(**_base_kwargs(error_patterns=patterns))
    assert result["needs_attention"] is False


def test_frequent_confusion_is_a_reason():
    confusions = [{"expected": "M", "predicted": "N", "count": 5}]
    result = compute_needs_attention(**_base_kwargs(confusions=confusions))
    assert result["needs_attention"] is True
    assert any("M" in r and "N" in r for r in result["reasons"])


def test_low_gesture_quality_with_enough_attempts_is_a_reason():
    sign_metrics = {"A": {"state": "PROFICIENT", "attempts": 10, "average_gesture_quality": 30.0}}
    result = compute_needs_attention(**_base_kwargs(sign_metrics=sign_metrics))
    assert result["needs_attention"] is True


def test_low_gesture_quality_with_too_few_attempts_is_not_a_reason():
    sign_metrics = {"A": {"state": "LEARNING", "attempts": 1, "average_gesture_quality": 20.0}}
    result = compute_needs_attention(**_base_kwargs(sign_metrics=sign_metrics))
    assert result["needs_attention"] is False


def test_reasons_are_human_readable_strings():
    result = compute_needs_attention(**_base_kwargs(days_since_last_practice=20))
    assert all(isinstance(r, str) and len(r) > 10 for r in result["reasons"])
