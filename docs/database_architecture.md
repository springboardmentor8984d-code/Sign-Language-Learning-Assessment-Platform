# Database Architecture

Sprint 3 output. PostgreSQL is now the persistent data layer for
users, learner profiles, course content, practice sessions, assessment
records, and lesson progress.

## Entity-relationship overview

```
User
 |
 +-- LearnerProfile (1:1)
 |
 +-- PracticeSession (1:many)
 |       |
 |       +-- AssessmentRecord (1:many)
 |
 +-- AssessmentRecord (1:many, denormalized user_id for direct querying)
 |
 +-- LearnerLessonProgress (1:many, unique per (user_id, lesson_id))

Course
 |
 +-- CourseModule (1:many, ordered by display_order)
       |
       +-- Lesson (1:many, ordered by display_order)
             |
             +-- PracticeSession (1:many, read-only relationship - no cascade)
             +-- AssessmentRecord (1:many, read-only relationship - no cascade)
```

## SQLAlchemy: synchronous, not async - and why

The existing FastAPI app (Sprint 1/2) is overwhelmingly synchronous:
most routes are plain `def`, and the handful of `async def` routes
(the real-time inference endpoints) already explicitly offload their
CPU-bound work to a threadpool via `run_in_threadpool` - they were
never relying on async for I/O concurrency in the first place.
Introducing async SQLAlchemy would have meant either:

1. Converting every route to `async def` and every service method to
   `async def`, touching essentially the entire codebase for a
   marginal benefit (FastAPI already runs sync `def` routes in a
   threadpool automatically, so a sync DB call in a sync route never
   blocks the event loop), or
2. Mixing sync and async DB sessions inconsistently, which is worse
   than picking one and being consistent.

**Decision: synchronous SQLAlchemy 2.x** (`create_engine`,
`sessionmaker`, `Session`), matching "the least disruptive
production-quality approach" - every existing route stays exactly the
shape it already was; only the two `async def` routes that now also
touch the database (`submit_attempt`, `process_live_frame` doesn't
touch the DB at all - see Phase 13 below) needed `run_in_threadpool`
wrapping around the DB-touching service call, which they already had
for the AI inference call anyway.

## What's stored vs. derived (the most important design decision in this sprint)

A value is a real column ONLY if it can't be correctly computed from
other rows. Getting this wrong is exactly how counters silently drift
from reality over time.

| Value | Stored? | Why |
|---|---|---|
| `PracticeSession.attempt_count` | **Derived** (`COUNT(*)` on `assessment_records` via `PracticeRepository.count_attempts`) | A stored counter could desync from the real attempts (a failed write, a race) - counting is always correct and the table is small per session. |
| `LearnerLessonProgress.status/attempts/correct_attempts/best_score/average_score` | **Derived** (`LearningPathService`/`ProgressService` aggregate `AssessmentRecord` at query time) | Same reasoning, at the lesson level. Only `viewed_at`/`last_practiced_at` are stored - neither can be computed from anything else (there's no other event that proves "they opened this lesson"). |
| `Lesson.recognition_available` | **Stored, but explicitly a snapshot** | This is the one deliberate exception. It's set by `scripts/seed_courses.py` from the same live-model-`classes_` check Sprint 2 used, but only at seed time, not on every request. Re-run the seed script after retraining/swapping the model to refresh it. Documented in three places so it's never mistaken for a live guarantee: `models.py`'s docstring, `scripts/seed_courses.py`'s docstring, and here. |
| `AssessmentRecord`'s metrics (confidence, stability_score, overall_score, etc.) | **Stored** | These are the actual output of one specific inference event - there's nothing else to derive them from, and they're exactly what Sprint 1/2 already produced per attempt. |

## Constraints

- `users.email` - `UNIQUE`, indexed.
- `courses.slug`, `lessons.slug` - `UNIQUE`, indexed (the primary keys are also stable string ids; slug is kept as its own unique column per the sprint brief's explicit schema, even though today `slug == id` for every seeded row).
- `learner_lesson_progress` - `UNIQUE(user_id, lesson_id)` (`uq_learner_lesson_progress_user_lesson`) - a learner has at most one progress row per lesson.
- `learner_profiles.user_id` - `UNIQUE` (1:1 with `users`).

## Indexes

Added where they support an actual query this app runs (not "every column"):

- `users.email` (login lookup)
- `courses.slug`, `lessons.slug`
- `assessment_records.user_id`, `.lesson_id`, and composite `(user_id, created_at)` / `(lesson_id, created_at)` - the dashboard/history queries filter by user or lesson and sort by recency.
- `practice_sessions.user_id`, `.lesson_id`
- `learner_lesson_progress.user_id`, `.lesson_id`
- `course_modules.course_id`, `lessons.module_id` (join paths)

## Cascade behavior (Phase 7 - read this before changing anything here)

- **User -> their own data**: `ON DELETE CASCADE` on `learner_profiles`, `practice_sessions`, `assessment_records`, `learner_lesson_progress`. Deleting a user's account correctly removes their own history - verified by `test_deleting_a_user_cascades_to_their_own_data`.
- **Course/CourseModule -> Lesson**: `ON DELETE CASCADE` - deleting a whole course/module is expected to remove its lessons (a genuine content-authoring operation).
- **Lesson -> PracticeSession/AssessmentRecord**: **`ON DELETE RESTRICT`, deliberately NOT cascade.** A lesson with any practice/assessment history literally cannot be deleted - the database will reject it with an `IntegrityError`. Historical learner data must never silently disappear because content was edited or removed. Verified by `test_foreign_key_restrict_prevents_deleting_a_lesson_with_history`. If a lesson genuinely needs retiring, deactivate it (`is_active = false`) instead of deleting the row.
- **PracticeSession -> AssessmentRecord**: `ON DELETE CASCADE` - an attempt only exists in the context of its session; there's no meaningful reason to keep an attempt after deliberately deleting the session it belongs to (this is different from the Lesson case, which is shared content, not a container the record belongs to).

## Transactions (Phase 12)

The one multi-write operation in the app is submitting a practice
attempt (`AssessmentService.submit_attempt`): it inserts an
`AssessmentRecord` and updates `LearnerLessonProgress.last_practiced_at`.
Both happen against the same `db: Session`, and either both succeed
(one `db.commit()` at the end) or neither does (`db.rollback()` in the
`except` block, then the exception re-raises so the API returns an
error instead of a silent partial success). See
`tests/test_database_integration.py::test_transaction_rollback_leaves_nothing_half_written`
for a test that forces a failure between the insert and the commit and
asserts nothing was left behind.

## Query efficiency (Phase 18)

- `CourseRepository.get_course()` uses `selectinload` to eager-load
  `Course -> CourseModule -> Lesson` in a small fixed number of
  queries, not one query per module/lesson.
- `ProgressService`/`LearningPathService` fetch a user's entire
  attempt history in ONE indexed query
  (`AssessmentRepository.list_all_for_user`, using the
  `(user_id, created_at)` index) and do the accuracy/streak/trend
  aggregation in Python on that single result set - deliberately not
  pushed further into SQL `GROUP BY` queries, since the existing,
  already-tested Sprint 1/2 aggregation logic was low-risk to keep as
  a single-query-then-Python-aggregate pattern rather than rewriting
  it as raw SQL for a data volume where it doesn't matter yet.

## Migration strategy

Alembic, `sqlalchemy.url` sourced programmatically from the same
`app/core/config.py` the rest of the app uses (see `alembic/env.py`) -
there's one source of truth for the connection string, not a second
copy in `alembic.ini`. `Base.metadata.create_all()` is never used
outside of documentation/examples - every schema change is a real,
versioned migration (`alembic revision --autogenerate` +
`alembic upgrade head`). Two migrations exist so far: the initial
schema, and a follow-up adding `courses.learning_objectives` (found
missing while wiring `CourseService` - a normal, realistic example of
iterative schema evolution, not a special case).

## Seeding vs. migrating (two different scripts, two different jobs)

- `scripts/seed_courses.py` - (re)builds course/module/lesson content
  from the authored source (`app/content/alphabet_content.py`).
  Idempotent by primary-key upsert. Run this any time content changes
  or the model's recognition capability needs re-snapshotting.
- `scripts/migrate_legacy_data.py` - one-time migration of the
  pre-Sprint-3 JSON files (`reports/users.json`, `sessions.json`,
  `attempts_log.json`, `lesson_views.json`) into PostgreSQL. Also
  idempotent (matches on natural keys/existing ids) but conceptually a
  one-time operation, not something you'd run repeatedly in normal
  operation. Does not touch or delete the original JSON files.

## Known limitation: legacy multi-tenancy gap

The pre-Sprint-3 JSON storage was single-tenant (no `user_id` on
sessions/attempts at all). `migrate_legacy_data.py` attributes all
migrated legacy sessions/attempts to the first migrated user, since
`PracticeSession.user_id` is now a required foreign key and there's no
way to recover "who" a legacy session belonged to if it was never
recorded. This is a one-time, documented data-migration limitation,
not an ongoing behavior - every session/attempt created going forward
is genuinely per-user.
