# Sprint 6 — Practice Recommendation Engine

Executable version: `app/analytics/recommendation_engine.py`. This is
a **rule/statistical engine**, not machine learning - see
`docs/xgboost_decision.md` for why ML wasn't introduced this sprint.
Every recommendation is derived from real, persisted attempts; nothing
is random or fabricated (Sprint 6's Critical Rule).

## Inputs

Per learner: their full attempt history (`AssessmentRecord` rows), the
per-sign metrics/states (Phase 3-4), sign-level mastery (Phase 21),
the confusion matrix (Phase 6), the platform's lesson catalog
(recognition mode / practice-enabled / recognition-available flags per
lesson), lesson-progress rows (viewed/practiced), and the flagship
course's progression order.

## Ranking Formula (Phase 18)

```
priority = 0.35 x weakness + 0.20 x confusion + 0.15 x recency
         + 0.15 x learning_path + 0.15 x practice_deficit
```

Weights live in `constants.RECOMMENDATION_WEIGHTS` (configurable in one
place, not hardcoded per call site). Every factor is normalized to
0-1 before weighting:

- **weakness** = `1 - recent_accuracy` for the sign in question.
- **confusion** = that sign's total confusion-pair count, normalized
  against the learner's single highest confusion count (so the most-
  confused sign always scores 1.0, others scale relative to it).
- **recency** = `days_since_practice / 30`, capped at 1.0 ("long time
  since practice" saturates at 30 days - practicing yesterday vs. 45
  days ago are both meaningfully "not recent," but 45 days isn't
  treated as infinitely more urgent than 30).
- **learning_path** = 1.0 only for `CONTINUE_LEARNING_PATH`
  candidates (their entire reason for existing IS the path), 0
  otherwise.
- **practice_deficit** = used by types that specifically flag "you
  haven't practiced this at all despite viewing it" (see
  `TAKE_ASSESSMENT` below); not every candidate type uses every
  factor - each type only sets the factors that are actually
  meaningful for it (see each `_..._candidates()` function).

Each recommendation type does **not** necessarily use all five
factors - e.g. `CONTINUE_LEARNING_PATH` priority is a simple
course-order-based ranking (earlier lessons rank slightly higher),
since "weakness"/"confusion" don't apply to content the learner hasn't
touched yet.

## Recommendation Types (Phase 17)

| Type | Trigger | `basis` |
|---|---|---|
| `PRACTICE_WEAK_SIGN` | Sign state is `WEAK` or `DEVELOPING` (≥3 attempts) | performance |
| `REVIEW_CONFUSED_SIGNS` | Sign appears as the `expected` side of a real confusion pair | performance |
| `IMPROVE_STABILITY` | ≥30% of a sign's attempts were flagged `UNSTABLE` | performance |
| `REVISIT_LESSON` | Gesture quality for a sign declined ≥10 points, early vs. recent (non-overlapping windows) | performance |
| `CONTINUE_LEARNING_PATH` | Next not-started lesson in course order | learning_path |
| `MAINTENANCE_PRACTICE` | A `MASTERED`/`PROFICIENT` sign is due for review (past its spaced-review interval) | performance |
| `TAKE_ASSESSMENT` | Lesson was viewed but never actually attempted | performance |

**Hard rule (Phase 16):** none of `PRACTICE_WEAK_SIGN`,
`REVIEW_CONFUSED_SIGNS`, `IMPROVE_STABILITY`, or `REVISIT_LESSON` are
ever generated for a sign whose lesson is dynamic, has
`practice_enabled=False`, or `recognition_available=False` - the
platform genuinely cannot AI-assess it, so recommending "practice"
there would be recommending against a wall
(`_is_practiceable()` gates every performance-based candidate
generator). Verified by
`test_dynamic_sign_never_recommended_for_ai_practice`.

## Diversity (Phase 19)

Candidates are sorted by priority, then greedily selected with two
caps: **at most 2 recommendations of the same type**, and **at most
one recommendation per sign** (whichever type reaches that sign
first, at the highest priority, wins the slot). Target output is 5;
if diversity constraints leave fewer than 3, the gap is backfilled
**only** with additional learning-path candidates (never by fabricating
a performance claim just to hit a minimum count).

## Cold Start (Phase 20)

Fewer than 3 total meaningful attempts across the whole learner
history → **only** `CONTINUE_LEARNING_PATH` candidates are generated
(the next few not-started lessons in course order), each marked
`"basis": "learning_path"`. No weak-sign, confusion, or mastery claims
are made about a learner the platform has essentially no data on - the
response's top-level `"cold_start": true` flag lets the frontend show
appropriately hedged copy ("Get started with..." rather than "You're
struggling with...").

## Response Shape

```json
{
  "type": "PRACTICE_WEAK_SIGN",
  "sign": "M",
  "lesson_id": 13,
  "priority": 0.91,
  "reason": "Your recent accuracy for 'M' is 52%, and it's been confused with another sign 4 times.",
  "supporting_metrics": {"recent_accuracy": 0.52, "attempts": 8, "confusion_count": 4},
  "suggested_action": "start_practice",
  "basis": "performance"
}
```

Every `reason` string is generated from the actual `supporting_metrics`
on that same object - never a canned sentence disconnected from the
numbers next to it.

## Limitations (honest, not hidden)

- Weights are HEURISTIC, not learned from data - see
  `docs/xgboost_decision.md` for why a statistical/rule engine was
  chosen over ML this sprint, and what would need to be true before
  that changes.
- The confusion-normalization ("relative to the learner's single
  highest confusion count") means a learner with only mild confusion
  overall will still see it ranked as "high" relative to their own
  history - this is intentional (it's still their biggest issue) but
  worth knowing it's a per-learner relative scale, not an absolute one.
- `IMPROVE_STABILITY`'s 30% threshold and `REVISIT_LESSON`'s 10-point
  decline threshold are both heuristic constants in
  `recommendation_engine.py`, not centralized in `constants.py` (they're
  specific to this one module's internal logic, not shared platform
  thresholds) - flagged here for visibility if they ever need tuning.
- `MAINTENANCE_PRACTICE`'s due-for-review check reuses
  `REVIEW_INTERVAL_DAYS` (Phase 22) but does not yet account for how
  *badly* overdue a sign is beyond a simple threshold crossing - a
  sign 1 day overdue and one 100 days overdue currently get similar
  treatment beyond the priority formula's mild recency-based scaling.
