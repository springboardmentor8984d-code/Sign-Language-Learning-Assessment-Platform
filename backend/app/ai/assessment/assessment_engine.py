"""
assessment_engine.py
-----------------------
Sprint 5: the orchestrator that ties together geometry
(gesture_analyzer.py), reference profiles (reference_profiles.py),
deviation analysis (deviation_analysis.py), and feedback
(feedback_rules.py) into one structured AssessmentResult.

Called from assessment_service.py with exactly what it already has
after a prediction - this module does NOT call MediaPipe, the
classifier, or touch the database. Pure function of its inputs, so
it's cheap to unit-test (Phase 31) and cheap to call on the hot path
(Phase 30 - see its own docstring on cost).
"""

import logging
import time

from app.ai.assessment import feedback_rules, gesture_analyzer, reference_profiles
from app.ai.assessment.deviation_analysis import analyze_deviations
from app.schemas.assessment_result import AssessmentResult, ComponentScores, DetectedIssue, FeedbackBlock

logger = logging.getLogger(__name__)

ENGINE_VERSION = "v1"

# Phase 27: heuristic thresholds, explicitly labeled (not data-derived
# like the finger-state thresholds in the reference profile file -
# these are choices about how to REACT to a given quality/stability
# level, which isn't itself a statistical property of the training
# data to derive from).
QUALITY_CORRECT_THRESHOLD = 80.0   # gesture_quality_score at/above this + correct classification -> CORRECT
STABILITY_UNSTABLE_THRESHOLD = 0.5  # realtime_pipeline's 0-1 stability_score below this -> UNSTABLE

# Phase 15: weights for combining quality/confidence/stability into
# overall_assessment_score. Documented, centralized, tunable - not
# hidden inline math. This is Sprint 5's ONE-ATTEMPT score, explicitly
# NOT the platform-level learner performance formula (40/25/15/10/10) -
# that is out of scope this sprint (Phase 15's explicit instruction).
_OVERALL_SCORE_WEIGHTS = {"correct": 0.4, "quality": 0.35, "confidence": 0.15, "stability": 0.10}

# Phase 14: weights combining the 0-100 component scores into
# gesture_quality_score. Finger configuration (joint angles) carries
# the most weight since it's the most direct, best-evidenced signal;
# shape (fingertip spacing) next; orientation last, since Phase 6
# deliberately limits how much that component can claim to measure.
_QUALITY_COMPONENT_WEIGHTS = {"finger_configuration": 0.55, "shape": 0.35, "orientation": 0.10}


def assess(
    *, expected_sign: str, predicted_sign: str | None, classification_confidence: float | None,
    landmarks: list[float] | None, frame_status: str, stability_score_0_1: float,
    model_version: str | None, confidence_threshold: float,
) -> AssessmentResult:
    """
    frame_status: "ok", or one of the existing live-pipeline statuses
    ("no_person", "multiple_people", "no_hand", "partial_hand",
    "partial_body") - see the state-machine note in the module
    docstring and docs/sign_accuracy_assessment.md §7 for why this
    parameter exists even though today's submit_attempt call site only
    ever passes "ok" (NoHandDetectedError already short-circuits
    earlier in the current pipeline - this keeps the policy layer
    ready to receive a real status from the live pipeline without
    changing its own logic later).
    """
    start = time.perf_counter()

    correct = bool(predicted_sign) and predicted_sign.strip().lower() == expected_sign.strip().lower()
    stability_score_100 = round(stability_score_0_1 * 100, 2)

    features = gesture_analyzer.compute_geometric_features(landmarks) if landmarks else None
    orientation = gesture_analyzer.hand_orientation(landmarks) if landmarks else {}
    profile = reference_profiles.get_profile(expected_sign)
    profile_version = reference_profiles.get_profile_version()

    deviations = analyze_deviations(features, profile) if (features and profile) else []
    issues = [
        DetectedIssue(feature=d.feature, finger=d.finger, category=feedback_rules.deviation_to_feedback(d)[0],
                       direction=d.direction, severity=d.severity, message=feedback_rules.deviation_to_feedback(d)[1])
        for d in deviations
    ]

    finger_cfg_score = feedback_rules.finger_configuration_score(deviations)
    shp_score = feedback_rules.shape_score(deviations)
    orient_score = feedback_rules.orientation_score(orientation)
    component_scores = ComponentScores(
        finger_configuration_score=finger_cfg_score, shape_score=shp_score,
        orientation_score=orient_score, stability_score=stability_score_100,
    )

    if features is None:
        # No hand geometry at all to assess (frame_status will already be
        # non-"ok" in every real call site, but this stays defensive) -
        # 0, never a false-perfect score from an empty deviations list.
        gesture_quality_score = 0.0
    elif profile is None:
        # No reference profile for this sign (e.g. model doesn't
        # support it, or profiles weren't built) - degrade honestly to
        # confidence/stability-only quality rather than fabricating a
        # geometry-based number with no reference to compare against.
        gesture_quality_score = round((classification_confidence or 0.0) * 100, 2)
    else:
        gesture_quality_score = round(
            _QUALITY_COMPONENT_WEIGHTS["finger_configuration"] * finger_cfg_score
            + _QUALITY_COMPONENT_WEIGHTS["shape"] * shp_score
            + _QUALITY_COMPONENT_WEIGHTS["orientation"] * orient_score,
            2,
        )

    state = _determine_state(
        frame_status=frame_status, correct=correct, confidence=classification_confidence,
        confidence_threshold=confidence_threshold, stability_score_0_1=stability_score_0_1,
        quality_score=gesture_quality_score,
    )

    feedback_dict = feedback_rules.build_feedback(deviations)
    feedback = _feedback_for_state(state, expected_sign, predicted_sign, feedback_dict)

    overall_score = round(
        _OVERALL_SCORE_WEIGHTS["correct"] * (1.0 if correct else 0.0)
        + _OVERALL_SCORE_WEIGHTS["quality"] * (gesture_quality_score / 100)
        + _OVERALL_SCORE_WEIGHTS["confidence"] * (classification_confidence or 0.0)
        + _OVERALL_SCORE_WEIGHTS["stability"] * stability_score_0_1,
        4,
    ) * 100
    overall_score = round(min(max(overall_score, 0.0), 100.0), 2)

    inference_time_ms = round((time.perf_counter() - start) * 1000, 3)
    logger.debug("assessment_engine: expected=%s predicted=%s state=%s quality=%.1f overall=%.1f (%.2fms)",
                 expected_sign, predicted_sign, state, gesture_quality_score, overall_score, inference_time_ms)

    return AssessmentResult(
        expected_gesture=expected_sign, predicted_gesture=predicted_sign, is_correct=correct,
        classification_confidence=classification_confidence, gesture_quality_score=gesture_quality_score,
        stability_score=stability_score_100, overall_assessment_score=overall_score, state=state,
        component_scores=component_scores, detected_issues=issues, feedback=feedback,
        model_version=model_version, reference_profile_version=profile_version,
        assessment_engine_version=ENGINE_VERSION, inference_time_ms=inference_time_ms,
    )


# Phase 12: priority order, highest first. A later condition is only
# ever reached if every earlier one didn't match - this is exactly
# what keeps NO_HAND from also producing a finger-position correction.
_FRAME_STATUS_TO_STATE = {
    "no_person": "NO_PERSON", "multiple_people": "MULTIPLE_PEOPLE",
    "no_hand": "NO_HAND", "partial_hand": "PARTIAL_HAND", "partial_body": "PARTIAL_HAND",
}


def _determine_state(*, frame_status, correct, confidence, confidence_threshold,
                      stability_score_0_1, quality_score) -> str:
    if frame_status in _FRAME_STATUS_TO_STATE:
        return _FRAME_STATUS_TO_STATE[frame_status]  # highest priority - input wasn't even valid

    if stability_score_0_1 < STABILITY_UNSTABLE_THRESHOLD:
        return "UNSTABLE"  # don't trust a shaky reading enough to do detailed geometry feedback

    if confidence is not None and confidence < confidence_threshold:
        return "LOW_CONFIDENCE"  # Phase 24: uncertainty, not a precise finger-position claim

    if not correct:
        return "WRONG_GESTURE"

    if quality_score >= QUALITY_CORRECT_THRESHOLD:
        return "CORRECT"

    return "CORRECT_BUT_IMPROVABLE"  # Phase 22


def _feedback_for_state(state: str, expected_sign: str, predicted_sign: str | None, feedback_dict: dict) -> FeedbackBlock:
    """Phase 21-24: the message shown depends on the STATE, not just the raw deviations -
    e.g. WRONG_GESTURE always leads with which letter was detected instead (Phase 23),
    LOW_CONFIDENCE never fabricates a precise correction (Phase 24)."""
    if state == "NO_PERSON":
        return FeedbackBlock(primary="No person detected. Make sure you're visible in the frame.", secondary=[])
    if state == "MULTIPLE_PEOPLE":
        return FeedbackBlock(primary="Multiple people detected. Only one person should be in frame.", secondary=[])
    if state == "NO_HAND":
        return FeedbackBlock(primary="No hand detected. Make sure your hand is clearly visible.", secondary=[])
    if state == "PARTIAL_HAND":
        return FeedbackBlock(primary="Your hand is partially out of frame. Move it fully into view.", secondary=[])
    if state == "UNSTABLE":
        return FeedbackBlock(primary="Hold the gesture steady for a little longer before submitting.", secondary=[])
    if state == "LOW_CONFIDENCE":
        return FeedbackBlock(
            primary="The gesture is unclear. Keep your hand fully visible and hold it steady, then try again.",
            secondary=[],
        )
    if state == "WRONG_GESTURE":
        primary = f"The detected sign looks closer to '{predicted_sign}' than '{expected_sign}'."
        secondary = [feedback_dict["primary"]] if feedback_dict.get("primary") else []
        secondary += feedback_dict.get("secondary", [])
        return FeedbackBlock(primary=primary, secondary=secondary[:2])
    if state == "CORRECT":
        return FeedbackBlock(primary=f"Good form. '{expected_sign}' is stable and matches the expected sign.", secondary=[])
    if state == "CORRECT_BUT_IMPROVABLE":
        primary = feedback_dict.get("primary") or "Good - close to the reference shape, with room to refine."
        return FeedbackBlock(primary=primary, secondary=feedback_dict.get("secondary", []))
    return FeedbackBlock(primary=None, secondary=[])
