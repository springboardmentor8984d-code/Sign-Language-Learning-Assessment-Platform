# MongoDB Decision

The original SRS lists MongoDB as a secondary database. Sprint 3 does
**not** add it.

## Where MongoDB could plausibly fit in the future

- **High-volume AI inference telemetry** - if a future sprint wants to
  log every single inference call (not just accepted attempts) for
  model-monitoring/drift-detection purposes, that's a much higher
  write volume than `assessment_records` (potentially every frame, not
  every attempt) with a much more flexible, evolving schema
  (whatever the monitoring tooling of the day wants to capture) -
  exactly MongoDB's sweet spot over a rigid relational table.
- **Flexible event logs** - a general-purpose "something happened"
  event stream (feature flags evaluated, A/B test exposures, etc.)
  that doesn't need relational integrity with `users`/`lessons`.
- **Raw learning-analytics events** - granular interaction events
  (hovered a lesson card, opened a module, scrolled the dashboard) for
  future product analytics, as opposed to the meaningful *learning*
  events (`viewed_at`, `last_practiced_at`, `AssessmentRecord`) already
  captured relationally.
- **Model feedback events** - a queue of "the model got this one
  wrong, a human should review it" items for a future active-learning
  pipeline, where the shape of what's captured will change release to
  release.

## Does PostgreSQL currently satisfy every transactional requirement?

**Yes.** Every piece of state Sprint 3 was asked to persist - users,
learner profiles, course/module/lesson content, practice sessions,
assessment records, lesson progress - is naturally relational: it has
clear foreign-key relationships, benefits from real constraints
(unique emails, unique per-user-per-lesson progress, restrict-on-delete
for historical records), and needs transactional guarantees (the
assessment-submission transaction in `AssessmentService.submit_attempt`).
None of it has the "high write volume with a loosely-defined, fast-
changing schema" shape that would justify MongoDB's tradeoffs.

## Decision

**Do not add MongoDB this sprint.** Adding a second database here would
be polyglot-persistence complexity in search of a problem that doesn't
exist yet - two connection strings, two sets of credentials, two
backup/restore stories, two things that can be down - for zero
functionality PostgreSQL can't already provide. If a future sprint
genuinely needs one of the use cases above (most plausibly: raw
per-frame inference telemetry at a volume/velocity where relational
writes become the bottleneck), that's the point to reconsider, with a
concrete workload driving the decision rather than the SRS listing it
as a category.
