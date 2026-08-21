# Sprint 6 — Learning Intelligence Engine

This document is the human-readable companion to `backend/app/analytics/*`
- every formula described here has an exact, tested implementation in
that package. If the two ever disagree, the code is what actually
runs; treat a mismatch as a bug in this doc, not license to trust the
doc over the code.

## Data sources (Phase 2)

Everything below is derived exclusively from PostgreSQL rows already
written by Sprint 3 (`PracticeSession`, `LearnerLessonProgress`) and
Sprint 5 (`AssessmentRecord`'s `gesture_quality_score`,
`assessment_state`, `component_scores`, `detected_issues`,
`stability_score`, `confidence`). No synthetic or experiment data is
ever used for learner-facing analytics.

## "Meaningful attempt" (used throughout)

An `AssessmentRecord` whose `assessment_state` is `CORRECT`,
`CORRECT_BUT_IMPROVABLE`, or `WRONG_GESTURE` - i.e. a genuine, stable,
confident classification attempt. States like `NO_PERSON`, `NO_HAND`,
`PARTIAL_HAND`, `UNSTABLE`, `LOW_CONFIDENCE`, `MULTIPLE_PEOPLE` are
real rows but not meaningful signal about sign *accuracy* - they're
excluded from accuracy/confusion/error-pattern math (though `UNSTABLE`
frequency is itself used as a signal - see Learning Velocity's
`IMPROVE_STABILITY` recommendation type). Legacy pre-Sprint-5 rows with
no `assessment_state` at all are treated as meaningful (they still have
valid `is_correct` data).

## Per-Sign States (Phase 3-4)

Every state threshold lives in `app/analytics/constants.py`, labeled
HEURISTIC (chosen by engineering judgment; the platform doesn't yet
have enough cross-learner history to statistically derive these - the
same honesty standard as `docs/xgboost_decision.md`). Revisit once
real usage data accumulates.

| State | Condition |
|---|---|
| `UNATTEMPTED` | 0 attempts |
| `INSUFFICIENT_DATA` | 1-2 meaningful attempts |
| `WEAK` | ≥3 attempts, recent accuracy < 50% |
| `DEVELOPING` | recent accuracy 50-75% |
| `STRONG` | recent accuracy 75-90%, OR ≥90% with < 5 attempts |
| `MASTERED` | recent accuracy ≥ 90% AND ≥ 5 attempts |

"Recent accuracy" = accuracy over the last 5 meaningful attempts for
that sign (or all of them, if fewer than 5 exist) - **never** all-time
accuracy alone, so a learner who struggled with a sign long ago but has
since improved isn't stuck labeled `WEAK` forever. A sign with 0
attempts can **never** appear in a "weakest signs" list -
`strongest_and_weakest()` explicitly filters out `UNATTEMPTED` and
`INSUFFICIENT_DATA` states before ranking.

## Error Patterns (Phase 5)

Aggregates `AssessmentRecord.detected_issues` (a real, per-attempt list
Sprint 5's geometry engine writes - categories: `THUMB_POSITION`,
`INDEX_FINGER`, `MIDDLE_FINGER`, `RING_FINGER`, `LITTLE_FINGER`,
`HAND_POSITION`, `HAND_ORIENTATION`, `FINGER_SPACING`,
`GESTURE_STABILITY`, `CAMERA_POSITION`, `CONFIDENCE`, `GENERAL`) across
meaningful attempts only. Each pattern reports a `count`, the
`affected_signs` it occurred on, and a `trend` (`improving` /
`worsening` / `stable` / `INSUFFICIENT_DATA`) comparing the
per-attempt occurrence rate in the first half of the learner's history
for that category against the second half - needs at least 6 total
occurrences of that category to say anything beyond
`INSUFFICIENT_DATA`. **No category is ever invented** - only categories
Sprint 5's engine itself assigned are counted.

## Confusion Analysis (Phase 6)

A flat list of `{expected, predicted, count}` built from meaningful,
**incorrect** attempts only (`is_correct == False` and
`predicted_gesture` is set) - a correct attempt has `expected ==
predicted` by definition, and `UNSTABLE`/`NO_HAND`/etc. frames are
excluded because they're not meaningful classification signal in the
first place. `confusion_count_for_sign()` sums a sign's involvement on
either side of any confusion pair - used by the recommendation
engine's confusion factor.

## Progress Trend (Phase 7)

For a given window (`7d` / `30d` / `all`), meaningful attempts are
split chronologically into an EARLY half and a RECENT half. **Each
half needs at least 3 meaningful attempts**, or the result is
`INSUFFICIENT_DATA` - a single decreased score can never flip the
verdict to `DECLINING`. Direction compares each half's average
`overall_score` (0-100 scale): `IMPROVING` if recent - early ≥ +5
points, `DECLINING` if ≤ -5, else `STABLE`.

## Learning Velocity (Phase 8)

Four interpretable components (documented in full in
`app/analytics/learning_velocity.py`'s module docstring):

- **`lessons_completed_last_7_days`** - lessons whose FIRST engagement
  (viewed_at if present, else the earliest attempt on that lesson)
  falls in the last 7 days.
- **`signs_reaching_proficiency`** - signs whose trailing 5-attempt
  window state first crossed into `STRONG`/`MASTERED` within the last
  7 days (walked chronologically, attempt-by-attempt).
- **`average_attempts_to_proficiency`** - across every sign that has
  EVER reached proficiency, the average attempt count it took. `None`
  if no sign has reached proficiency yet.
- **`velocity_trend`** - `signs_reaching_proficiency` this week vs. the
  prior 7-day window: `IMPROVING`/`DECLINING`/`STABLE`, or
  `INSUFFICIENT_DATA` if no sign has ever reached proficiency.

## Practice Consistency (Phase 9)

A 0-100 score over a 14-day window:
`60% × (active_days/14, capped at 100%) + 25% × (streak/7, capped) +
15% × regularity` (regularity = 100% if the longest gap is ≤3 days,
linearly reduced toward 0 as the gap grows). An "active day" requires
≥1 **meaningful** attempt that day - generating many raw webcam frames
in one sitting counts as exactly one active day, same as a single
attempt (verified by
`test_consistency_does_not_reward_raw_frame_volume`).

## Skill Improvement Rate (Phase 10)

Compares average `gesture_quality_score` in an early window (first 5
meaningful attempts) against a recent window (last 5) - windows are
guaranteed non-overlapping by construction (`_split()` falls back to a
true half-split when there aren't 10+ total attempts, rather than
letting `[:5]`/`[-5:]` overlap and dilute a real trend - this exact bug
was caught and fixed during development, see
`recommendation_engine.py`'s `_revisit_lesson_candidates`, which now
reuses this same safe split). Needs ≥6 total meaningful attempts or
returns a neutral 50 with `data_quality: "insufficient"` - never
silently zero, which would unfairly punish a brand-new learner. A
learner already near-perfect early on (≥95) has any negative delta
clamped to at most -5 (a ceiling effect, not a real decline).

## Mastery Model (Phase 21) — distinct from Sprint 2/3's lesson mastery

**Two separate, intentionally-not-merged concepts:**

1. `LearningPathService.get_mastery()` (Sprint 2/3, unchanged) - a
   **lesson-level**, 3-state model (`learning`/`practicing`/`proficient`)
   that powers course-progression UI. Left exactly as-is.
2. `app/analytics/mastery.py` (Sprint 6, new) - a **sign-level**,
   6-state model: `NOT_STARTED, LEARNING, PRACTICING, PROFICIENT,
   MASTERED, NEEDS_REVIEW`. `MASTERED` requires both high recent
   accuracy AND ≥5 attempts (never from one lucky attempt).
   `NEEDS_REVIEW` fires when a previously PROFICIENT/MASTERED sign's
   recent accuracy has dropped ≥20 points from its best-ever, OR it
   hasn't been practiced in 45+ days - a real regression/staleness
   signal, not a guess.

## Spaced Review (Phase 22)

`next_review_at` is computed on every request from
`REVIEW_INTERVAL_DAYS[mastery_state]` days after last practice - **never
persisted**. No new column or table was added for this: the platform's
attempt history for one learner is small enough that recomputing this
on read is cheap (consistent with Sprint 3's existing "derive, don't
duplicate" philosophy - see `app/database/models.py`'s own docstring),
and a persisted, potentially-stale `next_review_at` would itself become
a second source of truth to keep in sync with the mastery state it was
computed from.

## Why No `LearnerAnalyticsSnapshot` Table (Phase 26)

Considered and deliberately not built. Every analytics computation here
operates on one bulk fetch of one learner's attempts (a single indexed
query) and computes everything else in Python - the same, already-proven
pattern `ProgressService` has used since Sprint 3. At today's realistic
per-learner data volumes this is fast enough to run per-request (see
Phase 32/Performance Impact in the final report); a snapshot table
would only add a second, potentially-stale copy of the truth to keep in
sync, for a performance problem that doesn't yet exist. Revisit if/when
per-learner attempt counts grow by orders of magnitude.

## Versioning (Phase 27)

`ANALYTICS_ENGINE_VERSION`, `RECOMMENDATION_ENGINE_VERSION`, and
`PERFORMANCE_SCORE_VERSION` (all `"v1"` today) are centralized in
`app/analytics/constants.py` and returned in every relevant API
response, so a future formula change is detectable by API consumers
rather than silently changing numbers under the same version.
