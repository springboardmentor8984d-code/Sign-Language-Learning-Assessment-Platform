# Sprint 6 — XGBoost Decision

Required by Phase 33 before any model training is even considered.

## What exactly would XGBoost predict?

The only candidate targets that make sense for this platform today are:
1. "Will this learner get their next attempt at sign X correct?"
2. "Which of these candidate recommendations will the learner act on?"
3. "How many more attempts until this learner reaches proficiency on sign X?"

## Do we have a labelled target?

Partially, for (1) only - `AssessmentRecord.is_correct` is a real,
persisted binary label per attempt. (2) has no label at all (the
recommendation engine is new this sprint; there is no click-through/
acceptance data yet - it doesn't exist to train on). (3) is derivable
in principle but only for the small number of signs any given learner
has already reached proficiency on - see below.

## Do we have enough learner-level training examples?

**No, not defensibly.** As of this sprint:
- The platform has no production learner base yet - all attempt data
  in the system is from development/test seeding and manual QA, not
  real independent learners.
- Even in a mature deployment, per-learner attempt counts for any
  single sign are small (tens, not thousands) - Sprint 6's own
  thresholds (`MIN_ATTEMPTS_FOR_RELIABLE_STATE = 3`,
  `MASTERED_MIN_ATTEMPTS = 5`) exist precisely because that's already
  the edge of what's statistically meaningful per learner.
- A cross-learner model (predicting from population data rather than
  one learner's own history) would need many learners x many attempts
  x labelled outcomes - an order of magnitude more real usage than
  exists today.

## Would a rule/statistical recommendation engine currently be more
## explainable and reliable?

**Yes, clearly.** Every recommendation in Sprint 6's engine traces to a
specific, human-readable fact ("your recent accuracy for M is 52%, and
you've confused it with N 4 times") pulled directly from the learner's
own persisted attempts. A model trained on today's insufficient data
would either (a) badly overfit to seed/QA data that doesn't represent
real learners, or (b) require broad regularization that would make it
behave like a slightly-obscured version of the same rules already
implemented explicitly - with none of the transparency and all of the
"why did it recommend this" opacity.

## Decision

**Architecture is XGBoost-ready, but current data is insufficient for
a defensible production model.**

Specifically, what would need to change before revisiting this:
- A real, deployed learner base generating genuine attempt data over
  weeks/months (not seed/QA data).
- A real target with enough positive AND negative examples per
  candidate feature - e.g., for target (1), enough learners x signs x
  attempts that a train/validation split wouldn't just be re-learning
  today's heuristic thresholds with extra steps.
- Ideally, some ground truth on recommendation *usefulness* (did the
  learner who got a `PRACTICE_WEAK_SIGN` recommendation actually
  improve on that sign afterward) - which requires the current
  rule-based engine to have been in production long enough to generate
  that outcome data in the first place. In other words: the rule
  engine built this sprint is the natural data-generating step that
  would eventually make an ML approach evaluable.

No XGBoost model was trained for Sprint 6. If real usage data
eventually justifies revisiting this, any resulting model should be
built as an **isolated experiment** first (a separate, offline-evaluated
artifact) and only ever replace the production recommendation engine
after a real evaluation shows it outperforms the current
rule/statistical approach - never swapped in silently.
