# Administrator Dashboard

## User management (`/admin/users`, `/admin/users/{id}/role`, `/admin/users/{id}/status`)

Search, pagination, role filter (Sprint 4, unchanged). Safe fields
only - id, name, email, role, is_active, created_at. Password hashes,
refresh-token hashes, and JWT secrets are never returned by any admin
endpoint (verified in `test_admin_system_status_hides_secrets` and by
inspection of every response-building line in `admin.py`).

### Role management safety (Phase 16)

Enforced server-side (`app/api/admin.py`), not just by hiding the
button in the UI:
- Only an administrator can call `PATCH /admin/users/{id}/role` -
  every other role gets 403 (`test_learner_cannot_change_own_role`,
  `test_instructor_cannot_change_roles`, `test_trainer_cannot_change_roles`).
- The last active administrator cannot demote/deactivate themselves
  (prevents a platform lockout) - Sprint 4's existing guard, unchanged.
- Deactivating an account immediately revokes all of that user's
  refresh tokens (Sprint 4, unchanged) - a deactivated account cannot
  silently keep a session alive.

## Assignment management (`/admin/assignments`)

Create/list/remove instructor-learner and trainer-learner assignments.
Reuses the Sprint 4 `StaffLearnerAssignment` model and its DB-level
unique constraint (`uq_staff_learner_assignments_pair`) - creating the
same pair twice reactivates the existing row rather than duplicating
it (verified by `test_duplicate_assignment_prevented`). Removing an
assignment denies the corresponding staff member's access to that
learner on their very next request (`test_assignment_removal_denies_access_immediately`)
- there is no caching layer to go stale.

## Course management (`/admin/courses`, `/admin/courses/{id}/status`, `/admin/modules/{id}`, `/admin/lessons/{id}`)

Reuses `CourseRepository.upsert_course/module/lesson` (the same
idempotent upsert the Sprint 2/3 seed script uses) rather than a
second CRUD implementation. **AI capability protection (Phase 21)**:
`recognition_available`, `model_label`, and `practice_enabled` are
NEVER accepted from the admin request body - they are always
recomputed server-side from the real deployed model's capability
(`app/content/recognition_support.is_recognition_available`), exactly
like the seed script. An admin editing a dynamic sign's title/instructions
cannot make it claim AI support that doesn't exist
(`test_admin_cannot_fabricate_ai_recognition_support`).

## Platform analytics (`/admin/analytics/platform`, `/admin/analytics/difficult-signs`)

`PlatformAnalyticsService` - genuinely distinct from per-learner
`AnalyticsService`: total users by role, active learners (30d),
active courses, total practice sessions, total accepted assessments,
recent activity (7d), and average platform-wide gesture quality (a
SYSTEM metric, explicitly not presented as anyone's individual
performance score). Difficult-signs aggregation requires a configurable
minimum sample count (`min_samples`, default 5) before reporting a
sign at all - never declares a sign "hardest" from one attempt.

## System status (`/admin/system/status`)

API status, database connectivity (`SELECT 1`, not a real table
query), AI engine loaded state, active model version, assessment
engine version, reference profile version. Deliberately excludes:
`DATABASE_URL`, `SECRET_KEY`, any environment variable, any filesystem
path.

## Audit logging

See `docs/audit_logging.md`.
