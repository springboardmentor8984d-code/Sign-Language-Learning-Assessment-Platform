"""
deviation_analysis.py
------------------------
Sprint 5 / Phase 9: compares a learner's live geometric features
against the expected sign's reference profile (built from real
training data - see reference_profiles.py) and produces structured
deviations, each with a severity.

Evidence discipline (the phase's explicit requirement): a deviation is
only reported when the live value falls meaningfully outside the
reference's observed range (beyond p10/p90, not just "not exactly the
median"). A feature landing between p10 and p90 - the range 80% of
real correct training samples actually fell into - is treated as
normal human variation, not an error. This is what keeps the engine
from manufacturing a precise-sounding correction out of ordinary
noise.
"""

from dataclasses import dataclass

# Only these features drive learner-facing feedback (Phase 10's
# category list is finger/hand-shape focused) - fingertip-distance and
# spread features contribute to the deviation list but aren't
# individually named in FEATURE_TO_FINGER, so they show up under
# GENERAL/FINGER_SPACING in feedback_rules.py instead of a specific finger.
FEATURE_TO_FINGER = {
    "thumb_mcp_angle": "thumb", "thumb_dip_angle": "thumb",
    "index_mcp_angle": "index", "index_dip_angle": "index",
    "middle_mcp_angle": "middle", "middle_dip_angle": "middle",
    "ring_mcp_angle": "ring", "ring_dip_angle": "ring",
    "pinky_mcp_angle": "pinky", "pinky_dip_angle": "pinky",
}

# A deviation needs to clear this many "widths beyond the p10-p90 band"
# to be reported at all - below this, it's within normal variation.
# Severity then scales from 0 (right at the edge) to 1 (a large,
# unambiguous deviation), capped at 1.0. This is a heuristic scaling
# choice, not a statistically derived p-value - documented as such in
# docs/sign_accuracy_assessment.md.
_MIN_SEVERITY_TO_REPORT = 0.15
_SEVERITY_SCALE_BANDS = 3.0  # a deviation 3x the p10-p90 half-width out counts as maximum severity


@dataclass
class Deviation:
    feature: str
    finger: str | None
    direction: str  # "above_range" | "below_range"
    severity: float  # 0.0-1.0
    live_value: float
    reference_median: float
    reference_range: tuple[float, float]  # (p10, p90)


def analyze_deviations(live_features: dict[str, float], profile: dict) -> list[Deviation]:
    """
    live_features: output of gesture_analyzer.compute_geometric_features()
    profile: one class's entry from reference_profiles.get_profile(sign)
             (i.e. {"sample_count": ..., "features": {name: {median,std,p10,p90}}})

    Returns deviations sorted by severity, descending. Empty list means
    "no meaningful deviation detected" - either genuinely well-formed,
    or (Phase 9) not enough evidence to say otherwise.
    """
    if not live_features or not profile:
        return []

    deviations = []
    for name, live_value in live_features.items():
        ref = profile.get("features", {}).get(name)
        if ref is None:
            continue

        p10, p90 = ref["p10"], ref["p90"]
        if p10 > p90:
            p10, p90 = p90, p10
        band_half_width = max((p90 - p10) / 2, 1e-6)

        if live_value < p10:
            distance_beyond = p10 - live_value
            direction = "below_range"
        elif live_value > p90:
            distance_beyond = live_value - p90
            direction = "above_range"
        else:
            continue  # inside the normal observed range - not a deviation

        severity = min(distance_beyond / (band_half_width * _SEVERITY_SCALE_BANDS), 1.0)
        if severity < _MIN_SEVERITY_TO_REPORT:
            continue  # too small to be reported as meaningful evidence (Phase 9)

        deviations.append(Deviation(
            feature=name, finger=FEATURE_TO_FINGER.get(name), direction=direction,
            severity=round(severity, 4), live_value=round(live_value, 4),
            reference_median=ref["median"], reference_range=(p10, p90),
        ))

    deviations.sort(key=lambda d: d.severity, reverse=True)
    return deviations
