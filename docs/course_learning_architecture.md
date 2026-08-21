# Course Learning Architecture

Sprint 2 output. Extends Sprint 1's stabilized foundation with a real
Course -> Module -> Lesson -> Practice -> Assessment -> Progress
architecture, replacing the old hardcoded 5-lesson (A-E) list.

## The full pipeline

```
Course (e.g. "ASL Alphabet Fundamentals")
    |
CourseModule (e.g. "Module 1: A-F")
    |
Lesson (e.g. letter "A" - description, instructions, meaning,
    |        difficulty, recognition_mode, recognition_available,
    |        model_label, practice_enabled, learning_objectives, media)
    |
Practice (POST /practice/start - gated by CourseService.get_practice_capability())
    |
[reuses Sprint 1's real-time AI pipeline verbatim - no duplicated
    MediaPipe/model code anywhere in the learning module]
    |
Assessment (AssessmentService.submit_attempt - unchanged core logic,
    |        next_lesson_id now resolved via CourseService, gated on `correct`)
    |
Progress (ProgressService + LearningPathService - accuracy/mastery/
             completion, safe for lessons with zero attempts)
```

## Storage model (unchanged principle from Sprint 1)

Course/module/lesson content is still in-memory Python data
(`app/content/alphabet_content.py` + `app/content/course_catalog.py`),
built once by `CourseService` and served through a clean read-only
interface (`get_courses`, `get_course`, `get_modules`,
`get_lessons_for_module`, `get_lesson`, `get_next_lesson`,
`get_practice_capability`, ...). This interface is intentionally the
same shape a database-backed implementation would expose - moving to
PostgreSQL in a later sprint means rewriting what's inside
`CourseService`'s methods, not the routers, not the frontend, and not
`assessment_service.py`/`practice.py`, which only ever call this
service's public methods.

Session/attempt/user storage is exactly what Sprint 1 left it as -
flat JSON files - untouched by Sprint 2.

## Why lesson IDs are still plain sequential ints (1-26, A-Z in order)

`SessionResponse.lesson_id`, `AttemptRecord.lesson_id`, and the
practice/assessment flow throughout Sprint 1's code are typed as plain
`int`. Rather than introduce a new id scheme (UUIDs, slugs-as-ids) that
would have meant touching every one of those call sites, Sprint 2 kept
the lesson id space simple and sequential, in alphabetical order. This
is a deliberate content-authoring choice already documented in
`app/content/alphabet_content.py`'s module docstring, not an
accidental coupling.

## A-Z content coverage

All 26 letters have real lesson content - hand-shape description,
step-by-step formation instructions, meaning, difficulty, and learning
objectives. Organized into 4 modules (A-F, G-L, M-R, S-Z) under one
course, "ASL Alphabet Fundamentals" (category: Beginner Sign Language).
See `docs/alphabet_support_matrix.md` for the full per-letter
breakdown.

The other 5 SRS categories (Intermediate/Advanced Sign Language,
Everyday Communication, Educational Vocabulary, Professional
Communication) exist as real, valid `Course` catalog entries
(`GET /courses` lists them, `GET /courses/{id}` returns a real object)
but with zero modules and `is_active: false` - deliberately not
populated with placeholder lessons just to look complete.

## Static vs. dynamic recognition

**This is the most important architectural rule in this sprint**: a
sign's `recognition_mode` (`static` or `dynamic`) is an ASL fact (J and
Z require tracing motion, every other letter is a held hand-shape),
while `recognition_available` is computed **live, from the actual
deployed model's `classes_`** (`app/content/recognition_support.py`) -
never assumed, never hardcoded as "J/Z are unsupported" independent of
what the model can really do. A sign is `recognition_available` only
if it's `static` AND the model's real `classes_` includes its exact
label. This means:

- If the model were retrained and accidentally dropped support for,
  say, "M", the app would immediately and correctly report
  `recognition_available: false` for M - no content edit required.
- Dynamic signs (J, Z) can never accidentally show as
  `recognition_available: true`, even if a class named "J" somehow
  appeared in a model's `classes_` - because a per-frame classifier
  cannot genuinely assess motion regardless of what its label set says.

## Current model limitations (carried over from Sprint 1, still true)

The deployed classifier is a per-frame `RandomForestClassifier`
trained on static hand landmarks - it has no memory across frames and
cannot represent motion. See `docs/model_registry.md` for the full
detail. No new ML work was done this sprint - Sprint 2 was explicitly
scoped to *content and architecture*, not model training (the same
`model_v1.joblib` from Sprint 1 is untouched).

## Practice availability rules (Phase 9, enforced in `CourseService.get_practice_capability`)

In order, the first matching rule wins:

1. Lesson doesn't exist -> `LESSON_NOT_FOUND`
2. `recognition_mode == "dynamic"` -> `DYNAMIC_RECOGNITION_NOT_AVAILABLE`
3. `practice_enabled == False` -> `PRACTICE_NOT_ENABLED`
4. Model's real `classes_` doesn't include this letter -> `MODEL_DOES_NOT_SUPPORT_LABEL`
5. Otherwise -> `practice_available: true`

`POST /practice/start` checks this *before* creating a session and
returns the capability object directly (HTTP 200) instead of a
session, or an error, for any lesson that fails these checks - never a
500 for a normal "this content isn't AI-practicable" outcome.

## Lesson completion vs. gesture mastery (Phase 15/16 - deliberately separate)

- **Completion** (`LearningPathService`): "has the learner engaged with
  this lesson at all" - viewed it (`POST /lessons/{id}/view`, called by
  the frontend's lesson detail page) OR attempted practice on it (any
  attempt, regardless of correctness). This is intentionally easy to
  satisfy - it is not a skill measurement.
- **Mastery** (`LearningPathService.get_mastery`): `not_started` /
  `learning` / `practicing` / `proficient`, from attempt count +
  accuracy + confidence. Explicitly a **foundation**, not the final SRS
  weighted performance score - the thresholds
  (`_PROFICIENT_ACCURACY`, `_PRACTICING_ACCURACY`, etc.) are simple and
  documented as provisional in the code itself.

A dynamic sign (J/Z) can be `completed` (via viewing) while its
mastery stays `not_started` forever, since AI practice - and therefore
gesture mastery - genuinely isn't possible for it yet. This is correct
behavior, not a bug.

## Progress integration (Phase 17)

`ProgressService`'s existing weakest/strongest-sign logic was already
safe against zero-attempt letters before this sprint (it only ever
iterates over letters that appear in the attempts log, so an
unattempted letter simply never shows up as "weak" - verified, not
assumed, with `test_unattempted_letters_never_appear_in_weakest_list`).
Sprint 2 adds an explicit `alphabet_coverage` field to the dashboard
(`{total_letters, attempted_letters, unattempted_letters}`) so "8 of 26
letters practiced" is visible directly, rather than only inferable
from what's absent elsewhere.

## Auto-Next (Phase 13)

Optional, off by default, toggled per-session in the Practice page.
Only ever scheduled after `result.correct === true` AND a
`next_lesson_id` is present (the backend guarantees `next_lesson_id`
is `null` for any incorrect/rejected attempt - see
`AssessmentService.submit_attempt`). After a 1.5s pause (so the
learner can see the "Correct" result), the frontend fetches the next
lesson:

- If it's AI-practicable, a new session starts automatically.
- If it's a dynamic/unsupported sign (e.g. advancing from I -> J), auto-next
  **does not** silently open a fake assessment - it shows the lesson as
  a learning-only page, marks it viewed, pauses auto-next, and lets the
  learner manually continue from there. This is the "show the learning
  lesson" option from the two choices the spec offered (as opposed to
  silently skipping ahead to the next practicable letter) - chosen
  because skipping silently would hide that J/Z exist at all in the
  normal course flow.
- `GET /lessons/{id}/next-supported-lesson` additionally exposes the
  "skip straight to the next AI-practicable letter" lookup, for a
  future UX that wants to offer that as an explicit choice instead.

## Future course expansion

Adding a new course category with real content later is: add a new
`app/content/<category>_content.py` module shaped like
`alphabet_content.py`, a `CourseService._build_<category>_course()`
method following the same pattern, and register it in
`get_courses()`/`get_course()`. No router, schema, or frontend
component needs to change - they're all written against the
Course/Module/Lesson schemas, not against "the alphabet" specifically.
