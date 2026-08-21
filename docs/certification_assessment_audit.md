# Sprint 8 / Phase 0 — Certification & Formal Assessment Audit

Performed before any Sprint 8 code changes. Read every file listed
below directly (not assumed from naming) before writing this.

## 1. Existing "assessment" naming is already used for something else

**Critical finding, drives Phase 1's design:** `AssessmentRecord`,
`AssessmentService`, and `AssessmentResult` (Sprint 5) all refer to
**one scored PRACTICE attempt** (one webcam capture -> one predicted
sign -> one row), not a formal, multi-item, pass/fail exam. There is
no existing concept of "a defined set of required items a learner must
complete under controlled conditions to earn a credential" anywhere in
the codebase. This is exactly Sprint 8's gap to fill - Phase 1's
Practice/Formal-Assessment split is not renaming existing things, it's
introducing a genuinely new, parallel concept and naming it so it
doesn't collide with Sprint 5's existing vocabulary (`AssessmentDefinition`,
`AssessmentAttempt`, `AssessmentItem`, `AssessmentItemResult` - all new
tables, `AssessmentRecord` untouched).

## 2. Practice vs. formal assessment overlap

**Classification: real overlap in the AI pipeline only, not in data
model or semantics.** `PracticeSession` (Sprint 3) has no
`assessment_id`, no `attempt_number`, no `passed`, no `time_limit`, no
concept of "required items" - it is, and should remain, a free-form
practice container (start → any number of attempts → end). Reusing it
as a fake exam (Sprint 8's explicit prohibition) would mean bolting
exam-only fields onto a table whose every existing consumer
(`ProgressService`, `LearningPathService`, Sprint 6 analytics) assumes
"any number of casual attempts, no pass/fail, no time pressure." New
tables are the right call, confirmed by reading every consumer, not
assumed.

**What genuinely IS shared, and must stay shared (Phase 7):** the AI
inference path itself - `GestureService.predict()` ->
`app.ai.assessment.assessment_engine.assess()`. Read directly:
`AssessmentService.submit_attempt()` calls exactly these two, in this
order, and nothing else touches MediaPipe/the RandomForest/the
geometry engine. Sprint 8's `FormalAssessmentService` will call the
exact same two functions, writing into `AssessmentItemResult` instead
of `AssessmentRecord` - zero second inference implementation.

## 3. Learner progress / course completion

`LearningPathService.get_course_progress()` (Sprint 2/3) already
computes lesson-level completion (`viewed OR attempted`) - reused
as-is for Sprint 8's "required learning content completed" eligibility
condition (Phase 17), not reimplemented.

## 4. Sprint 6 scoring

`app/analytics/performance_score.py::compute_performance_score()` is
the single source of truth for the 40/25/15/10/10 SRS score. Read
directly: it takes `attempts` + `course_progress_summaries` and
returns `overall_score` plus a `data_quality` flag. Sprint 8's
certification eligibility policy (Phase 17-18) calls this function
through `AnalyticsService`, exactly as-is - it does **not**
recalculate any component, and does not embed a second copy of the
0.40/0.25/0.15/0.10/0.10 weights anywhere.

## 5. Report generation / PDF infrastructure

**Classification: REAL, directly reusable.** `report_export_service.py`
already generates PDFs via `fpdf2` (`FPDF` class - confirmed by
reading the actual import and usage, not assumed from the package
name). `requirements.txt` already pins `fpdf2>=2.7.0`. Sprint 8's
certificate PDF generator (Phase 24) reuses the same library and the
same "build in memory, write to a controlled `reports/`-style
directory" pattern - it does **not** introduce a second PDF library.
**Gap:** no QR code library is installed - `qrcode` was added to
`requirements.txt` this sprint specifically for Phase 26.

## 6. RBAC

Fully real and reusable as-is: `require_role(UserRole.administrator)`,
`require_any_role(...)`, `require_staff_access_to_learner` (Sprint 4,
extended Sprint 6/7). Sprint 8's assessment/certificate endpoints reuse
these dependencies unchanged - no new RBAC primitive is needed, only
new call sites.

## 7. Audit logs

**Classification: REAL, append-only, directly reusable.**
`AuditLogRepository.record()` (Sprint 7) has no update/delete method by
design. Sprint 8 adds new `action` string values
(`ASSESSMENT_CREATED`, `ASSESSMENT_UPDATED`, `ASSESSMENT_ACTIVATED`,
`CERTIFICATE_ISSUED`, `CERTIFICATE_REVOKED`) through the exact same
`.record()` call already used by `api/admin.py` for user/role/course
changes - not a new logging mechanism.

## 8. Database models / migrations

Confirmed by reading `models.py` directly: `User`, `Course`,
`CourseModule`, `Lesson`, `PracticeSession`, `AssessmentRecord`,
`LearnerLessonProgress`, `LearnerStaffNote` (Sprint 7),
`AuditLog` (Sprint 7). Current migration head:
`28dfdc8d2b29` (Sprint 7 staff notes + audit log). No
`AssessmentDefinition`/`AssessmentItem`/`AssessmentAttempt`/
`AssessmentItemResult`/`Certificate` tables exist yet - Sprint 8 adds
these as new, additive, forward-only migrations (Phase 40) on top of
`28dfdc8d2b29`.

## 9. Hardcoded scores / certificates

**None found.** Grepped the entire `backend/app` tree for
`passed = True`, `certificate`, `score = 100` and equivalents - no
existing code path fabricates a score or certificate. This audit's
finding is that the *feature doesn't exist yet*, not that an existing
insecure version needs fixing - Sprint 8's security requirements
(Phase 47: reject client-supplied `score`/`passed`/`gesture_quality`)
apply to new code being written correctly from the start, not a
retrofit.

## 10. Existing baseline test run

`pytest` run before any Sprint 8 change: **299 passed** (Sprint 1-7's
full suite, including `test_sprint7_dashboards.py`), 0 failures. This
is the exact baseline every Sprint 8 regression check (Phase 45-49,
"REGRESSION REQUIREMENTS") is measured against.

## Summary table

| Area | Classification | Sprint 8 action |
|---|---|---|
| "Assessment" naming (Sprint 5) | REAL, means something different | New Sprint 8 tables use distinct names (`AssessmentDefinition`/`AssessmentAttempt`/`AssessmentItem`/`AssessmentItemResult`) to avoid collision |
| Practice/PracticeSession | REAL, wrong shape for a formal exam | New tables, not reused - documented above |
| AI inference pipeline | REAL, must be shared | Reused via the same two function calls, zero duplication |
| Course completion | REAL, reusable | Reused via `LearningPathService` |
| Sprint 6 SRS score | REAL, reusable | Reused via `AnalyticsService`/`compute_performance_score` |
| PDF infrastructure | REAL, reusable | Reused (`fpdf2`) |
| QR capability | MISSING | Added (`qrcode` dependency) |
| RBAC | REAL, reusable | Reused unchanged |
| Audit logs | REAL, reusable | Reused unchanged, new action types |
| Certificate/formal-exam data model | MISSING (this sprint's job) | New, additive migrations |
| Hardcoded/insecure scoring | NOT FOUND | N/A - built correctly from the start |
