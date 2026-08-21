# Staff/Admin Dashboard Audit (Sprint 7, Phase 0)

Read directly from the Sprint 4/6 codebase before building anything.

## What already existed

- **Object-level authorization** (`app/services/auth_dependency.py::require_staff_access_to_learner`):
  fully real - resolves fresh on every request (no caching), allows an
  active administrator OR an instructor/trainer with a currently-active
  `StaffLearnerAssignment` row, denies everyone else with 403/404. This
  is exactly the primitive Sprint 7's "CRITICAL RULE" demanded, and it
  was NOT modified this sprint - only reused.
- **Admin backend** (`app/api/admin.py`): user list/get/role-change/status-change
  (with last-admin-lockout protection and refresh-token revocation on
  deactivation), assignment create/remove, and one admin analytics
  passthrough route - all REAL, all already tested
  (`tests/test_rbac_and_admin.py`).
- **Staff backend** (`app/api/staff.py`): `require_staff_access_to_learner`-gated
  routes for progress/analytics/errors/recommendations on one specific
  `learner_id` - REAL, reuses Sprint 6's `AnalyticsService` (no
  duplicated formula).
- **Analytics engine** (`app/analytics/`, `app/services/analytics_service.py`):
  rich, real, tested - performance score (the actual SRS 40/25/15/10/10
  formula), sign metrics, trends, consistency, error patterns,
  confusion matrix, recommendations. Sprint 7 must call these, never
  reimplement them.
- **Frontend**: `AdminUsers.jsx` (105 lines) - a genuine, working admin
  users UI. `StaffLearners.jsx` (67 lines) - explicitly self-labeled as
  a **PLACEHOLDER**: it lists assigned learner IDs and dumps raw JSON
  from one endpoint with a code comment reading "full dashboard UI... is
  explicitly out of scope for THIS sprint" (i.e., deferred to Sprint 7).
  `RequireRole.jsx` - a real frontend route guard (UX convenience only,
  not a security boundary - the docstring already says so correctly).

## What was missing (Sprint 7's actual scope)

- Any real Instructor/Trainer dashboard UI (PLACEHOLDER only, per above).
- Any Admin UI beyond user management (no courses/assignments/analytics/system/audit views at all).
- Needs-attention classification (did not exist in any form).
- Staff notes (no model, no endpoint, no UI).
- Instructor/trainer report generation for an assigned learner (learner-only report endpoint existed; no staff-scoped equivalent).
- Trainer-specific aggregate metrics distinct from instructor metrics (no trainer-specific endpoint existed at all).
- Platform-wide (not per-learner) analytics (no service existed).
- Admin course management CRUD (courses were seed-script-only, no admin edit path).
- System status endpoint (only the general `/ready` existed, no admin-specific/AI-versioned view).
- Audit logging (no model, no table, no endpoint).

## Security risks found

None in the existing authorization code itself - it was already sound.
The risk was entirely on the "what Sprint 7 might build carelessly"
side: any new staff/admin route added without reusing
`require_staff_access_to_learner`/`require_role` would have
reintroduced exactly the vulnerability Sprint 4 closed. Every new route
in this sprint (`staff.py` additions, `admin.py` additions) was
verified to use one of these two existing dependencies - none defines
its own authorization check.

## Hardcoded/placeholder data found

`StaffLearners.jsx`'s raw JSON dump (not really "fake data" - it's
real API data, just not designed for consumption) was the only
placeholder UI found. No backend endpoint returned fabricated metrics.
