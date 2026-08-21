# Sprint 6 / Phase 0 — Learning Intelligence Audit

Performed before any Sprint 6 code changes. Classifies every existing
analytics-adjacent calculation as **REAL**, **DERIVED**, **HARDCODED**,
**DUPLICATED**, or **PLACEHOLDER**.

## 1. `ProgressService.get_dashboard()` (`app/services/progress_service.py`)

**Classification: REAL + DERIVED.** Reads every `AssessmentRecord` for
the user (one indexed query), then computes in Python: total attempts,
accuracy%, per-sign accuracy, most-mistaken signs, a naive
strongest/weakest-5 list, a daily streak, average classifier
confidence, and recent history. All of it is a genuine function of
persisted rows - nothing fabricated.

**Gap found (the exact one Sprint 6 Phase 4 warns about, though not
yet triggered today):** `weakest_alphabets` is built from
`per_sign_accuracy`, which is keyed only by *attempted* signs
(`per_sign_total`) - so a 0-attempt sign correctly never appears. But
a sign with **one** attempt that happened to be wrong gets `accuracy:
0.0` and can rank as "weakest" alongside signs with 20 real attempts -
there's no minimum-sample gate. This is DERIVED but statistically
unreliable at low sample counts; Sprint 6's `UNATTEMPTED` /
`INSUFFICIENT_DATA` states (Phase 4) fix this without touching this
method (it's left alone for the existing `/progress/dashboard`
consumer - see Phase 1 below for why a new module was added instead
of editing this one).

**Not used by Sprint 6's new engine (deliberately):** `alphabet_coverage`
duplicates work the new per-sign engine also does; not removed (Sprint
6 instruction: "do not rewrite working analytics unnecessarily" and
`/progress/dashboard` is still a live, tested endpoint), but the new
`/analytics/me/signs` endpoint is the one source of truth going
forward for anything sign-level.

## 2. `ProgressService.get_assessment_report()`

**Classification: REAL + DERIVED**, same data source as above, adds a
5-bucket chronological accuracy trend (`_bucketed_accuracy`). This is
a genuinely different (and reasonable) approach from Sprint 6's
window-based `IMPROVING/STABLE/DECLINING` trend (Phase 7) - buckets
show shape over the whole history; Sprint 6's trend answers a sharper
question ("is the *recent* window better than the *early* window,
with a minimum-sample gate"). Both are kept; they answer different
questions and neither duplicates the other's *logic*, only its data
source.

## 3. `LearningPathService.get_mastery()` / `get_course_progress()`

**Classification: REAL + DERIVED**, and already gets several Sprint 6
principles right *by construction*: a 0-attempt lesson is explicitly
`"not_started"`, never `"weak"` (Phase 4's exact requirement, already
true here at the *lesson* level). Mastery uses a real minimum-sample
gate (`_PROFICIENT_MIN_ATTEMPTS = 3`, `_PRACTICING_MIN_ATTEMPTS = 2`) -
also already aligned with Sprint 6 Phase 21's "do not mark MASTERED
from one successful attempt."

**Kept unchanged, not superseded:** this is *lesson-level content
engagement* mastery (3 states: learning/practicing/proficient) used by
the existing course-progression UI. Sprint 6 Phase 21 asks for a
richer *sign-level* 6-state model (`NOT_STARTED, LEARNING, PRACTICING,
PROFICIENT, MASTERED, NEEDS_REVIEW`) for analytics/recommendations -
these are two different, legitimately separate concepts (documented
explicitly in `docs/learning_intelligence.md` §Mastery Model so the
two are never confused). `get_course_progress()`'s `completed_count /
total_count` is reused as-is for Sprint 6's Lesson Completion score
component (Phase 11) rather than reimplemented.

## 4. Sprint 5 assessment fields on `AssessmentRecord`

**Classification: REAL, currently under-used.** Every row already
carries `gesture_quality_score`, `assessment_state`, `component_scores`,
`detected_issues`, `stability_score`, `model_version`,
`assessment_engine_version` - genuinely computed per-attempt by
`app/ai/assessment/assessment_engine.py` (geometry-based, not a
classifier-confidence shortcut - confirmed by reading it directly, not
assumed). **None of this is read by any existing analytics code** -
`ProgressService` only reads `is_correct`/`confidence`/`overall_score`,
which predate Sprint 5. Sprint 6's entire per-sign/error/confusion/
gesture-accuracy engine is built specifically to finally use this data.

## 5. `detected_issues` / error categories

**Classification: REAL.** `feedback_rules.py`'s `CATEGORIES` set
(`THUMB_POSITION`, `INDEX_FINGER`, `HAND_ORIENTATION`,
`GESTURE_STABILITY`, etc.) are genuinely assigned per-deviation from
real geometric comparison against reference profiles - not
placeholders, not anatomical claims invented for Sprint 6. Sprint 6's
error-pattern aggregation (Phase 5) only aggregates categories that
already exist in this real taxonomy; it never invents a new category
or claims a body-part issue Sprint 5 didn't actually detect.

## 6. Confusion (expected vs. predicted gesture)

**Classification: REAL raw data, PLACEHOLDER analytics (none exist
yet).** `AssessmentRecord.expected_gesture` / `predicted_gesture` are
stored on every row - real data - but no code anywhere aggregates them
into a confusion matrix today. Sprint 6 Phase 6 is genuinely new
functionality, not a rewrite.

## 7. `assessment_state` values relevant to "don't count noise as confusion"

**Classification: REAL**, and directly usable for Sprint 6 Phase 6's
requirement. States `NO_PERSON`, `MULTIPLE_PEOPLE`, `NO_HAND`,
`PARTIAL_HAND`, `UNSTABLE`, `LOW_CONFIDENCE` are all real, engine-set
values (see `assessment_engine.py::_determine_state`) - confusion
analysis filters these out by construction (only rows where
`predicted_gesture` reflects a real, stable, confident classification
attempt contribute), not by a new ad-hoc filter invented this sprint.

## 8. Learning velocity, practice consistency, skill improvement, weighted
performance score, recommendations

**Classification: PLACEHOLDER (do not exist at all before Sprint 6).**
No code computes any of these today. Built from scratch in Sprint 6,
entirely from the real persisted fields audited above - no synthetic
data, no random values (Sprint 6's Critical Rule).

## Summary table

| Area | Classification | Sprint 6 action |
|---|---|---|
| Dashboard totals/accuracy/streak | REAL, DERIVED | Left as-is (Phase 0: don't rewrite working analytics) |
| Weakest/strongest-5 (no min-sample gate) | DERIVED, statistically fragile | Superseded for analytics use by new per-sign engine with explicit states (old endpoint untouched) |
| Lesson-level mastery (3-state) | REAL, DERIVED | Kept; documented as distinct from new sign-level 6-state model |
| Lesson completion % | REAL, DERIVED | Reused directly as the Lesson Completion score component |
| Sprint 5 quality/state/issues fields | REAL, unused until now | Now the primary data source for per-sign, error-pattern, and gesture-accuracy analytics |
| Confusion matrix | Raw data REAL, analytics PLACEHOLDER | New in Sprint 6 |
| Learning velocity / consistency / improvement / SRS score / recommendations | PLACEHOLDER (nonexistent) | New in Sprint 6, entirely real-data-driven |

No hardcoded recommendations, no random/synthetic learner data, and no
mislabeled "machine learning" were found anywhere in the audited code.
