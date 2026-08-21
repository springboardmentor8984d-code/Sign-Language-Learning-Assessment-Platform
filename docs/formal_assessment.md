# Sprint 8 — Formal Assessment System

Executable reference: `app/services/formal_assessment_service.py`,
`app/services/formal_assessment_admin_service.py`,
`app/services/formal_assessment_constants.py`.

## Practice vs. Formal Assessment

|  | Practice (Sprint 3/5) | Formal Assessment (Sprint 8) |
|---|---|---|
| Table | `PracticeSession` / `AssessmentRecord` | `AssessmentAttempt` / `AssessmentItemResult` |
| Retries | Unlimited, any time | One graded capture per item per attempt; a new *attempt* is a new try, not a retry of one item |
| Feedback | Immediate, detailed, every time | Minimal capture-status only while `IN_PROGRESS` (Phase 8); full detail after submission |
| Purpose | Learning, correction, recommendations | Controlled evaluation, feeds certification |
| Scoring persisted where | `AssessmentRecord.overall_score` etc. | `AssessmentAttempt.score` / `.passed` |

These were never merged into one table - seeing why is the whole point
of `docs/certification_assessment_audit.md` §2. The two share only the
AI inference call chain (Phase 7), not the data model or retry
semantics.

## AI Engine Reuse (Phase 7)

```
Assessment Item
   -> GestureService.predict()            (same MediaPipe + RandomForest as practice)
   -> app.ai.assessment.assessment_engine.assess()   (same geometry/quality engine as practice)
   -> AssessmentItemResult
```

Temporal stability also reuses the exact same
`app.ai.ml.inference.realtime_pipeline` session type practice uses,
under a separate key namespace (`formal:{attempt_id}:{item_id}` vs.
practice's plain `session_id`) so the two flows' in-memory state can
never collide.

No second inference implementation exists anywhere in Sprint 8's code.

## Lifecycle (Phase 3)

```
                 start_attempt()
                       |
                       v
                 IN_PROGRESS  <---------------------+
                  |    |    |                        |
     (all required |    |    | (time_limit exceeded, |
      items         |    |    |  checked on every     |
      captured,      |    |    |  mutating call)       |
      submit_attempt)|    |    v                       |
                       |    | EXPIRED                  |
                       v    |                           |
                  SUBMITTED-+ -----------------------> (terminal;
                       |                                 no further
             score >= passing_score_snapshot?             mutation)
                  /          \
              PASSED         FAILED
             (terminal)     (terminal, but a NEW
                              attempt may start if
                              max_attempts allows)
```

`_ensure_in_progress()` is the ONLY function in
`FormalAssessmentService` allowed to check/advance this state machine
- every mutating method (item start, live-frame, item submit, final
submit) calls it first. No other code path can move an attempt out of
`IN_PROGRESS`.

## Supported Items (Phase 4)

An `AssessmentItem` may only reference a lesson whose
`recognition_mode == static` and `recognition_available == practice_enabled == true`
- enforced in `FormalAssessmentAdminService.add_item()`, which rejects
the request outright (400) rather than silently admitting a
dynamic/unsupported sign as a "machine-graded" item. Educational
completion (viewing all A-Z lesson content, dynamic signs included)
remains a *separate* eligibility condition (course_completed, Phase
17) from what the AI formal-assessment engine can grade.

## Item Scoring Formula (Phase 11)

```
item_score = 50% x correctness   (100 if correct else 0)
           + 35% x gesture_quality_score   (0-100, Sprint 5's geometry metric)
           + 15% x stability_score x 100    (0-1 native scale)
```

Clamped to 0-100. Deliberately NOT
`classification_confidence * 100` - confidence is the classifier's own
certainty in its top prediction, not a measure of whether the sign was
actually formed correctly or held steadily. Weights are centralized in
`formal_assessment_constants.py`, not scattered inline.

## Final Assessment Score (Phase 12)

```
final_score = sum(item_score x item_weight for captured items)
             / sum(item_weight for captured items)
```

Only items with a captured `AssessmentItemResult` contribute. All
`is_required=true` items must be captured before `/submit` is accepted
at all (Phase 12's "missing required items" case) - the endpoint
returns 400 listing exactly which signs are still needed, rather than
silently scoring a 0 for them.

## Pass/Fail (Phase 13)

```
passed = final_score >= passing_score_snapshot
```

`passing_score_snapshot` is copied onto the `AssessmentAttempt` at
start time from the assessment definition's *current* `passing_score`
- never re-read from the (possibly since-edited) definition at
submission time. This is what makes Phase 38 immutability real: an
admin changing `passing_score` next week cannot retroactively flip
someone's already-decided pass/fail outcome.

## Attempt Limits (Phase 15)

`max_attempts = null` means unlimited - documented explicitly, not an
accidental default. When set, enforcement is a simple server-side
count comparison in `start_attempt()`; no attempt limit is ever
checked or trusted from the client.

## Time Limits (Phase 16)

`expires_at` is computed **once**, at attempt-start time, from the
server clock (`datetime.now(UTC) + timedelta(seconds=time_limit_seconds)`)
and persisted. Every subsequent mutating call
(`_ensure_in_progress()`) re-checks `datetime.now(UTC) > expires_at`
against the database, independent of anything the client claims about
elapsed time. A frontend countdown is cosmetic only - the request that
arrives one second after expiry is rejected (409, attempt transitioned
to `EXPIRED`) regardless of what the browser's JS timer displayed.

## Security Model (Phase 9, 47-48)

- **No trusted client-supplied scoring fields exist anywhere in the
  request schemas.** `POST .../items/{id}/submit` accepts only a raw
  image file. `POST .../attempts/{id}/submit` accepts an empty body.
  There is no `score`, `passed`, or `gesture_quality` field for a
  client to populate even if it tried - see
  `tests/test_formal_assessment_engine.py` for the tests that would
  catch a regression here.
- **Ownership is enforced by returning 404, not 403**, for another
  learner's attempt (`_get_owned_attempt`) - this avoids confirming to
  an attacker that a given attempt ID exists at all before also
  telling them it isn't theirs.
- **Idempotent item submission** (Phase 10): a unique DB constraint on
  `(attempt_id, assessment_item_id)` backs an application-level
  check-first pattern; a retried HTTP request for an already-captured
  item returns the original result, never re-scores or duplicates.

## Known Limitation

Item weighting and required/optional items are supported, but there is
no partial-credit policy beyond the 0-100 continuous `item_score`
itself (e.g. no separate "half marks for a near-miss" concept) - the
geometry/stability/correctness blend already captures gradation within
a single item's score.
