# Sprint 6 — SRS Performance Score

Executable version of this document: `app/analytics/performance_score.py`.
Deterministic test of the exact formula:
`backend/tests/test_performance_score.py::test_exact_srs_formula`.

## The formula (Phase 14, fixed by the SRS - not tunable)

```
Performance Score =
    0.40 x Gesture Accuracy
  + 0.25 x Assessment Performance
  + 0.15 x Lesson Completion
  + 0.10 x Practice Consistency
  + 0.10 x Skill Improvement Rate
```

All five components are normalized to **0-100** before weighting. The
final score is clamped to 0-100 (defensive; the weighted sum of five
already-clamped 0-100 components can't actually exceed that range, but
the clamp costs nothing and guarantees the contract even if a component
formula changes later).

Verified example (from the sprint brief, exact):

| Component | Value | Weight | Contribution |
|---|---|---|---|
| Gesture Accuracy | 80 | 40% | 32.0 |
| Assessment Performance | 70 | 25% | 17.5 |
| Lesson Completion | 60 | 15% | 9.0 |
| Practice Consistency | 50 | 10% | 5.0 |
| Skill Improvement Rate | 40 | 10% | 4.0 |
| **Total** | | | **67.5** |

## Component 1: Gesture Accuracy (40%) — Phase 13

**NOT** the RandomForest classifier's confidence/probability. Purely
`AssessmentRecord.gesture_quality_score` - Sprint 5's geometry-derived
metric (finger configuration + hand shape + orientation, compared
against a reference profile).

**Aggregation:** `60% × (average over the last 10 meaningful attempts)
+ 40% × (average over ALL meaningful attempts)`. This blend means a
handful of very recent attempts can meaningfully move the component
(so genuine improvement shows up promptly), while the learner's whole
history still anchors it against one unusually good or bad recent
session swinging it too far.

`None` (not 0) if the learner has zero meaningful attempts - see
"Insufficient Data Policy" below for what happens to the overall score
in that case.

## Component 2: Assessment Performance (25%) — Phase 12

**Deliberately does NOT reuse `gesture_quality_score`** (that would
double-count the same signal Component 1 already captures). Instead:

```
score = 70% x (correctness_rate x 100) + 30% x (avg_classifier_confidence x 100)
```

`correctness_rate` = fraction of meaningful attempts where
`is_correct`. `avg_classifier_confidence` = average
`AssessmentRecord.confidence` (the RandomForest's own confidence in its
top prediction) over the same attempts. This component answers "did
the learner get the RIGHT sign, and was the model sure of it" - a
distinct question from "how geometrically clean was the hand shape,"
which is what Component 1 measures. If no `confidence` was recorded on
any attempt, falls back to using `correctness_rate` in its place
(never crashes, never silently substitutes zero).

## Component 3: Lesson Completion (15%) — Phase 11

Reused directly, unmodified, from
`LearningPathService.get_course_progress()`'s `completed_count /
total_count` across every course the platform offers - **not
reimplemented**. Completion there means "viewed OR attempted" (Sprint
2/3's existing rule, unchanged) - a lesson with a dynamic
(not-currently-AI-assessable) sign can still be completed by viewing
its content, so dynamic signs never make 100% completion mathematically
impossible.

## Component 4: Practice Consistency (10%) — Phase 9

The exact same 0-100 consistency score documented in
`docs/learning_intelligence.md` §Practice Consistency (14-day window,
60/25/15 split across active-days/streak/regularity).

## Component 5: Skill Improvement Rate (10%) — Phase 10

The exact same 0-100 improvement score documented in
`docs/learning_intelligence.md` §Skill Improvement Rate (early-vs-recent
`gesture_quality_score` comparison, neutral-50 fallback with
`data_quality: "insufficient"` when there's too little history).

## Insufficient Data Policy (Phase 15)

A missing component (e.g. a learner who has practiced plenty but never
looked at a single lesson, so Lesson Completion is undefined) is
**never silently treated as 0** - that would unfairly punish the
learner for a component that's simply unmeasured, not bad. Instead:

- The missing component falls back to a **neutral 50** for the
  weighted-sum calculation, and its name is listed in
  `missing_components` in the API response.
- `raw_components` in the response shows the true, unmodified value
  (including `None` where genuinely unmeasured) for transparency -
  `components` shows what was actually used in the formula (with the
  neutral-50 substitution applied where needed).
- `data_quality` is one of:
  - `"insufficient"` - zero meaningful attempts at all. The score is
    still computed (never withheld), but should be presented to the
    learner as "not enough data yet," not as a real assessment.
  - `"partial"` - some real data exists, but below
    `MIN_MEANINGFUL_ATTEMPTS_FOR_RELIABLE_SCORE` (5) or
    `MIN_ACTIVE_DAYS_FOR_RELIABLE_SCORE` (2), or a component is
    missing.
  - `"reliable"` - enough real history to trust the number.

## Score Bounds (Phase 14)

`weighted_sum()` is tested directly and exhaustively at the boundaries
(all-0, all-100, and out-of-range inputs like 150/-50) to guarantee the
overall score is **always** within 0-100 regardless of what upstream
component logic ever produces -
`test_score_always_within_0_100_even_with_extreme_inputs`.
