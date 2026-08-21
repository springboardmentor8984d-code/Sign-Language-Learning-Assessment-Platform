# Instructor Dashboard

## Permissions

Instructor role only. Access to a specific learner's data requires an
active `StaffLearnerAssignment` row for that instructor - enforced
server-side on every request via `require_staff_access_to_learner`
(see `app/services/auth_dependency.py`), never by the frontend alone.
Removing an assignment denies access on the very next request (no
caching, no stale grace period).

## Metrics (`GET /staff/dashboard`)

Assigned Learners, Active Learners (attempted at least once ever),
Average Performance Score, Average Lesson Completion, Learners Needing
Attention - all computed ONLY over the instructor's own assigned
learners (`AssignmentRepository.list_learners_for_staff`), never all
platform users.

## Learner list (`GET /staff/learners`)

Search (name, case-insensitive), pagination, and an optional
`needs_attention_only` filter. Each row is a real computed summary
(`_learner_summary()` in `staff.py`) - name, learning level, SRS
performance score, lesson-completion component, 30-day trend
direction, needs-attention flag.

## Learner detail

`GET /staff/learners/{id}/analytics/overview` - the exact same
`AnalyticsService.get_overview()` a learner sees about themselves,
scoped to an authorized `learner_id`. Includes the full SRS
performance-score breakdown (gesture accuracy / assessment performance
/ lesson completion / practice consistency / skill improvement rate),
strongest/weakest signs, 30-day trend, learning velocity.

`GET /staff/learners/{id}/recommendations` - Sprint 6's AI-generated
recommendations, read-only.

## Needs-Attention logic

See `docs/staff_admin_dashboard_audit.md`'s note and
`app/analytics/needs_attention.py`. Returns explicit reasons (declining
trend, 2+ weak signs, low practice consistency, prolonged inactivity,
a recurring non-improving feedback category, a frequent gesture
confusion, or sustained low gesture quality) - never a single opaque
score. All thresholds are named constants in `app/analytics/constants.py`.

## Reports

`GET/POST /staff/learners/{id}/report[/export]` reuses
`ProgressService.get_assessment_report()` and `ReportExportService` -
the exact same report-generation code a learner's own
`/reports/assessment` endpoint uses, scoped to an authorized
`learner_id`. Exported files use a `staff_report_{learner_id}` prefix
so they never collide with another export.
