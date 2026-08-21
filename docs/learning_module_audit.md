# Learning Module Audit (Sprint 2, Phase 1)

Written from reading the actual pre-Sprint-2 code before any changes
were made, not from assumption.

## Where lessons lived

`backend/app/content/lesson_service.py` held a **hardcoded Python list
of 5 dicts** (A-E only), each with `id`, `sign`, `description`,
`meaning`, `image`, `difficulty`, `expected_fingers`. No database, no
JSON file - a literal in-code list, rebuilt identically on every
`LessonService()` instantiation.

## How IDs were generated

Manually assigned integers 1-5, one per letter, in the list literal
itself - not auto-generated, not slug-derived.

## How practice selected a lesson

`POST /practice/start?lesson_id=<int>` (a plain query param, not a
JSON body) called straight into `AssessmentService.start_practice()`,
which called `SessionService.start_session()`. **Nothing validated that
the lesson_id actually existed** before creating a session - an
invalid id would create an orphaned session with no matching lesson,
only surfacing a problem later when something tried to look the
lesson back up.

## How the expected gesture reached assessment

`AssessmentService.submit_attempt()` re-fetched the lesson via
`self.lesson_service.get_lesson_by_id(session.lesson_id)` and used
`lesson.sign` (e.g. `"A"`) as the expected label, compared directly
against the model's predicted class label. This only works because
the model's `classes_` are themselves single uppercase letters
identical to `lesson.sign` - a coincidence of the current dataset, not
an explicit mapping (this became important - see `model_label` in the
new schema, which makes that relationship explicit and validated
rather than implicit).

## How "next lesson" worked (auto-advance)

`next_lesson_id = session.lesson_id + 1` - a bare arithmetic guess with
no relationship to any real course structure, and computed
**regardless of whether the attempt was correct or not** (so the
"Next Letter" button appeared even after a wrong/rejected attempt).
This was one of the first things Sprint 2 had to fix carefully, since
it's exactly the kind of implicit assumption that breaks the moment
lesson IDs stop being "just the alphabet in order" - which Sprint 2's
26-lesson course still deliberately preserves (ids 1-26, A-Z in
order) specifically so this arithmetic wasn't relied upon anymore
but nothing else that depended on `lesson_id` being a plain int had to change.

## How progress was associated with a lesson

`AttemptRecord` already included `lesson_id` (an int) at attempt-log
time (`reports/attempts_log.json`), and `ProgressService` aggregated
by `expected_sign`, not `lesson_id` directly - meaning "per-lesson"
progress was really "per-letter" progress. This remains true after
Sprint 2 (letters are still 1:1 with lessons in the alphabet course),
but the new `learning_path_service.py` aggregates by `lesson_id`
directly, which is the more correct join once courses stop being
1-lesson-per-letter in a future sprint.

## Content duplication between frontend and backend

None found. The old `Lessons.jsx` fetched everything from
`GET /lessons` + `GET /lessons/{id}` and rendered whatever came back -
no lesson content was hardcoded in the frontend. This made the Sprint
2 content swap (5 lessons -> 26 lessons, richer schema) safe to do
without touching lesson-rendering logic beyond what Phase 10/11 asked
for anyway.

## Hardcoded paths

`image: str` was a **required** field on the old lesson schema, but
`frontend/src/assets/` was empty (confirmed by listing it) - meaning
every lesson response, if it had actually been rendered anywhere,
would have pointed the frontend at a non-existent image path. Nothing
in the frontend actually read `lesson.image` (grepped for it - zero
matches), so this was latent, not yet a visible bug. Sprint 2 replaced
`image: str` (required) with `media: MediaReference` (`media_available: bool`,
defaulting to `False` since no real assets exist), so a future frontend
can render a placeholder instead of a broken `<img>` tag.

## Storage mechanism

In-memory Python list (lessons/courses) + flat JSON files for
sessions/attempts/users (unchanged from Sprint 1 - see
`docs/current_system_audit.md`). This audit's biggest concrete finding
was that "lesson storage" and "session/attempt storage" were two
completely different mechanisms even before Sprint 2 - Sprint 2 keeps
that same split (lesson storage: still in-memory Python, promoted to a
proper service layer; session/attempt storage: still flat JSON,
untouched).
