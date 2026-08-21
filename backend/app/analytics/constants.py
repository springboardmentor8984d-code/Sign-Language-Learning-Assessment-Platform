"""
constants.py
--------------
Sprint 6 / Phase 4 & 27: every threshold, window size, and version
string used by the analytics engine lives here, centrally, so nothing
is chosen silently inline in a formula somewhere. Each constant is
labeled HEURISTIC or DATA-DERIVED per Phase 4's explicit instruction -
today, everything here is HEURISTIC (chosen by engineering judgment,
documented and defensible) because the platform does not yet have
enough real cross-learner history to statistically derive thresholds
(the same honesty standard applied in docs/xgboost_decision.md).

Nothing in this file talks to the database - it's pure configuration,
safe to import from anywhere in the analytics package or its tests.
"""

# ---------------------------------------------------------------------
# Versioning (Phase 27) - bump whenever the corresponding formula changes.
# ---------------------------------------------------------------------
ANALYTICS_ENGINE_VERSION = "v1"
RECOMMENDATION_ENGINE_VERSION = "v1"
PERFORMANCE_SCORE_VERSION = "v1"

# ---------------------------------------------------------------------
# Recent-window sizes (Phase 3) - configurable, not hardcoded per call site.
# ---------------------------------------------------------------------
RECENT_WINDOW_SMALL = 5
RECENT_WINDOW_LARGE = 10

# ---------------------------------------------------------------------
# Per-sign state thresholds (Phase 4). HEURISTIC - chosen because the
# platform has no cross-learner statistical baseline yet to derive
# these from (see docs/learning_intelligence.md §Per-Sign States for
# the full rationale and the plan to revisit once real usage data
# accumulates).
#
# A sign's state is evaluated on its RECENT-window accuracy (last
# RECENT_WINDOW_SMALL meaningful attempts, or all attempts if fewer
# than that exist) - never on all-time accuracy alone, so a learner who
# was bad at a sign months ago but has since improved isn't stuck
# labeled WEAK forever.
# ---------------------------------------------------------------------
MIN_ATTEMPTS_FOR_RELIABLE_STATE = 3  # below this (but > 0): INSUFFICIENT_DATA, not WEAK
MASTERED_MIN_ATTEMPTS = 5             # a higher bar specifically for MASTERED - Phase 21: never from one lucky attempt

WEAK_ACCURACY_MAX = 0.50               # recent_accuracy < this -> WEAK
DEVELOPING_ACCURACY_MAX = 0.75         # < this -> DEVELOPING
STRONG_ACCURACY_MAX = 0.90             # < this -> STRONG; >= this (with enough attempts) -> MASTERED

SIGN_STATES = (
    "UNATTEMPTED", "INSUFFICIENT_DATA", "WEAK", "DEVELOPING", "STRONG", "MASTERED",
)

# ---------------------------------------------------------------------
# "Meaningful attempt" filter (Phases 3, 6, 12, 13) - the assessment
# states that represent a genuine, stable, confident classification
# attempt. Anything else (no hand, no person, unstable, low confidence)
# is real data but not a meaningful signal about sign ACCURACY - see
# assessment_engine.py's state machine, which this list mirrors.
# ---------------------------------------------------------------------
MEANINGFUL_ASSESSMENT_STATES = frozenset({
    "CORRECT", "CORRECT_BUT_IMPROVABLE", "WRONG_GESTURE",
})
NON_MEANINGFUL_ASSESSMENT_STATES = frozenset({
    "NO_PERSON", "MULTIPLE_PEOPLE", "NO_HAND", "PARTIAL_HAND", "UNSTABLE", "LOW_CONFIDENCE",
})

# ---------------------------------------------------------------------
# Progress trend (Phase 7). HEURISTIC minimum-sample + delta thresholds.
# ---------------------------------------------------------------------
TREND_MIN_ATTEMPTS_PER_HALF = 3   # need >= this many meaningful attempts in EACH of the early/recent halves
TREND_IMPROVING_DELTA = 5.0        # recent_avg - early_avg >= this (0-100 scale) -> IMPROVING
TREND_DECLINING_DELTA = -5.0       # <= this -> DECLINING
TREND_WINDOWS_DAYS = {"7d": 7, "30d": 30, "all": None}

# ---------------------------------------------------------------------
# Learning velocity (Phase 8).
# ---------------------------------------------------------------------
VELOCITY_RECENT_DAYS = 7
VELOCITY_PROFICIENCY_STATES = frozenset({"STRONG", "MASTERED"})  # "reaching proficiency" = crossing into one of these

# ---------------------------------------------------------------------
# Practice consistency (Phase 9). HEURISTIC weights - documented in
# docs/performance_scoring.md, tunable without touching the formula's
# call sites.
# ---------------------------------------------------------------------
CONSISTENCY_WINDOW_DAYS = 14
CONSISTENCY_ACTIVE_DAYS_WEIGHT = 0.60   # fraction of the 0-100 score from "active days / window days"
CONSISTENCY_STREAK_WEIGHT = 0.25        # fraction from current streak (capped)
CONSISTENCY_REGULARITY_WEIGHT = 0.15    # fraction from "no long gaps" (inverse of the longest inactivity gap)
CONSISTENCY_STREAK_CAP_DAYS = 7          # a 7+ day streak already earns the full streak-weight share
CONSISTENCY_MAX_GAP_FOR_FULL_CREDIT = 3  # gaps <= this many days don't reduce the regularity share at all
# A "meaningful practice session" for consistency purposes (Phase 9's
# explicit warning: don't reward raw webcam frame volume) = a
# PracticeSession that produced at least one AssessmentRecord.
MIN_MEANINGFUL_ATTEMPTS_PER_ACTIVE_DAY = 1

# ---------------------------------------------------------------------
# Skill improvement rate (Phase 10). HEURISTIC.
# ---------------------------------------------------------------------
IMPROVEMENT_MIN_TOTAL_ATTEMPTS = 6     # need at least this many meaningful attempts total to compare early vs recent
IMPROVEMENT_WINDOW_SIZE = 5             # "early" = first N, "recent" = last N (may overlap if total < 2N; handled explicitly)
IMPROVEMENT_NEUTRAL_SCORE = 50.0        # returned (with data_quality flagged) when there isn't enough data to compare
IMPROVEMENT_SCALING_POINTS_PER_SCORE_POINT = 2.0  # each 1-point gesture_quality delta moves the 0-100 improvement score by this many points, clamped

# ---------------------------------------------------------------------
# Insufficient-data / reliability policy (Phase 15). HEURISTIC.
# ---------------------------------------------------------------------
MIN_MEANINGFUL_ATTEMPTS_FOR_RELIABLE_SCORE = 5
MIN_ACTIVE_DAYS_FOR_RELIABLE_SCORE = 2
DATA_QUALITY_LEVELS = ("insufficient", "partial", "reliable")

# ---------------------------------------------------------------------
# Final SRS performance score weights (Phase 14) - fixed by the SRS,
# not tunable, but still centralized rather than inlined in the formula.
# ---------------------------------------------------------------------
PERFORMANCE_WEIGHTS = {
    "gesture_accuracy": 0.40,
    "assessment_performance": 0.25,
    "lesson_completion": 0.15,
    "practice_consistency": 0.10,
    "skill_improvement_rate": 0.10,
}
assert abs(sum(PERFORMANCE_WEIGHTS.values()) - 1.0) < 1e-9, "SRS performance weights must sum to 1.0"

# Gesture Accuracy component aggregation (Phase 13): blend of a
# recent-window average and an all-meaningful-attempts average, so one
# lucky/unlucky recent attempt can't swing the whole component, while
# recent performance still counts for more than ancient history.
GESTURE_ACCURACY_RECENT_WEIGHT = 0.6
GESTURE_ACCURACY_ALL_TIME_WEIGHT = 0.4

# Assessment Performance component (Phase 12): correctness-rate and
# classifier-confidence based - deliberately NOT gesture_quality_score
# (that's the Gesture Accuracy component) to avoid double-counting.
ASSESSMENT_PERFORMANCE_ACCURACY_WEIGHT = 0.7
ASSESSMENT_PERFORMANCE_CONFIDENCE_WEIGHT = 0.3

# ---------------------------------------------------------------------
# Recommendation engine (Phase 18). HEURISTIC weights, documented in
# docs/recommendation_engine.md. Configurable in one place.
# ---------------------------------------------------------------------
RECOMMENDATION_WEIGHTS = {
    "weakness": 0.35,
    "confusion": 0.20,
    "recency": 0.15,
    "learning_path": 0.15,
    "practice_deficit": 0.15,
}
assert abs(sum(RECOMMENDATION_WEIGHTS.values()) - 1.0) < 1e-9, "Recommendation weights must sum to 1.0"

RECOMMENDATION_TARGET_COUNT = 5           # Phase 19: aim for 3-5 total
RECOMMENDATION_MIN_COUNT = 3
RECOMMENDATION_MAX_PER_TYPE = 2           # diversity cap
RECOMMENDATION_RECENCY_CAP_DAYS = 30       # "long time since practice" saturates at this many days
COLD_START_MIN_MEANINGFUL_ATTEMPTS = 3     # Phase 20: fewer than this total -> cold start, learning-path only

# ---------------------------------------------------------------------
# Mastery model (Phase 21) - sign-level states used by analytics /
# recommendations. Deliberately distinct from LearningPathService's
# lesson-level 3-state mastery (Sprint 2/3, unchanged) - see
# docs/learning_intelligence.md §Mastery Model.
# ---------------------------------------------------------------------
MASTERY_STATES = (
    "NOT_STARTED", "LEARNING", "PRACTICING", "PROFICIENT", "MASTERED", "NEEDS_REVIEW",
)
NEEDS_REVIEW_RECENT_ACCURACY_DROP = 0.20   # recent accuracy this much below best-ever -> NEEDS_REVIEW even if once MASTERED/PROFICIENT
NEEDS_REVIEW_STALE_DAYS = 45                # a MASTERED/PROFICIENT sign not practiced in this many days -> NEEDS_REVIEW (spaced-review signal)

# ---------------------------------------------------------------------
# Spaced review (Phase 22) - computed on request, never persisted (see
# docs/learning_intelligence.md §Spaced Review for why no new column
# was added).
# ---------------------------------------------------------------------
REVIEW_INTERVAL_DAYS = {
    "MASTERED": 30,
    "PROFICIENT": 14,
    "NEEDS_REVIEW": 2,
    "PRACTICING": 5,
    "LEARNING": 3,
}

# ---------------------------------------------------------------------
# Needs Attention (Sprint 7 / Phase 6). HEURISTIC - explainable signals,
# not one arbitrary composite score (the sprint's explicit requirement).
# Each threshold below maps to exactly one possible reason string in
# app/analytics/needs_attention.py - tune here, not inline.
# ---------------------------------------------------------------------
NEEDS_ATTENTION_MIN_WEAK_SIGNS = 2          # >= this many signs in WEAK state -> a reason (one weak sign alone is normal early learning)
NEEDS_ATTENTION_CONSISTENCY_MIN = 30.0       # practice_consistency.score below this -> a reason
NEEDS_ATTENTION_INACTIVITY_DAYS = 14         # no meaningful attempt in this many days (given a practice history) -> a reason
NEEDS_ATTENTION_ERROR_PATTERN_MIN_COUNT = 5  # a single recurring feedback category at/above this count, not improving -> a reason
NEEDS_ATTENTION_CONFUSION_MIN_COUNT = 4      # a single confusion pair at/above this count -> a reason
NEEDS_ATTENTION_LOW_QUALITY_THRESHOLD = 50.0  # average_gesture_quality below this, with enough attempts to trust it -> a reason
NEEDS_ATTENTION_LOW_QUALITY_MIN_ATTEMPTS = MIN_ATTEMPTS_FOR_RELIABLE_STATE  # reuse the existing "enough data" bar, don't invent a second one
