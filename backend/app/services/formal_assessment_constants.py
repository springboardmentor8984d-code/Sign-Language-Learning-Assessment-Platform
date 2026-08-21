"""
formal_assessment_constants.py
----------------------------------
Sprint 8: centralized, documented constants for the formal assessment
engine - mirrors the pattern `app/analytics/constants.py` established
in Sprint 6 (nothing chosen silently inline in a formula).
"""

FORMAL_ASSESSMENT_ENGINE_VERSION = "v1"

# ---------------------------------------------------------------------
# Phase 11: item score formula. Deliberately NOT
# `classification_confidence * 100` (the sprint brief's explicit
# warning) - blends correctness, geometric gesture quality, and
# temporal stability, matching the same three signals Sprint 5/6 treat
# as meaningful, just weighted for a single graded item rather than an
# aggregate.
#
#   item_score = 50% correctness (100 if correct else 0)
#              + 35% gesture_quality_score (0-100, Sprint 5's geometry metric)
#              + 15% stability_score (0-1 native scale, scaled to 0-100)
#
# Clamped to 0-100. See docs/formal_assessment.md §Item Scoring.
# ---------------------------------------------------------------------
ITEM_SCORE_CORRECTNESS_WEIGHT = 0.50
ITEM_SCORE_GESTURE_QUALITY_WEIGHT = 0.35
ITEM_SCORE_STABILITY_WEIGHT = 0.15

# ---------------------------------------------------------------------
# Phase 8: formal-assessment feedback policy. During an ACTIVE attempt,
# item submission responses are limited to these capture-status labels
# only - no per-finger correction, no "try curling your thumb more"
# style detail (that's reserved for AFTER submission, Phase 34).
# Mirrors (and reuses the values of) the existing
# assessment_engine's non-meaningful state machine - see
# app/analytics/constants.py::NON_MEANINGFUL_ASSESSMENT_STATES.
# ---------------------------------------------------------------------
CAPTURE_REJECTED_MESSAGES = {
    "NO_PERSON": "No person detected. Please position yourself in front of the camera.",
    "MULTIPLE_PEOPLE": "More than one person detected. Only the learner should be in frame.",
    "NO_HAND": "No hand detected. Please show your hand clearly to the camera.",
    "PARTIAL_HAND": "Hand is only partially visible. Please reposition your hand.",
    "UNSTABLE": "Gesture not held steady enough. Please hold the sign steady and try again.",
    "LOW_CONFIDENCE": "Capture unclear. Please try again with better lighting/framing.",
}
CAPTURE_ACCEPTED_MESSAGE = "Capture accepted."

# States that DO produce a scored, persisted AssessmentItemResult - see
# app/analytics/constants.py::MEANINGFUL_ASSESSMENT_STATES (reused, not
# redefined, to avoid two slightly-different lists drifting apart).
from app.analytics.constants import MEANINGFUL_ASSESSMENT_STATES  # noqa: E402
