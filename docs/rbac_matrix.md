# Sprint 4 — RBAC Matrix

This matrix documents only permissions that are actually implemented
and enforced in code (Phase 34's explicit instruction: "do not document
permissions that code does not enforce"). Each row links to the
dependency/check that enforces it.

| Resource / Action                                   | LEARNER | INSTRUCTOR | TRAINER | ADMIN | Enforced by |
|-------------------------------------------------------|:---:|:---:|:---:|:---:|---|
| Register (self-signup)                                | ✅ (always creates learner) | – | – | – | `UserRegister` schema has no `role` field |
| Login                                                  | ✅ | ✅ | ✅ | ✅ | `AuthService.authenticate` |
| View own profile (`GET /profile`)                      | ✅ | ✅ | ✅ | ✅ | `get_current_active_user` (scoped to caller id) |
| Edit own safe profile fields (`PATCH /profile`)         | ✅ | ✅ | ✅ | ✅ | `ProfileUpdateRequest` allow-list schema |
| Change own password                                    | ✅ | ✅ | ✅ | ✅ | `get_current_active_user` |
| Log out / log out all own sessions                      | ✅ | ✅ | ✅ | ✅ | `get_current_active_user` |
| View published courses / lessons                        | ✅ | ✅ | ✅ | ✅ | no role restriction (public content once authenticated) |
| Start own practice sessions                              | ✅ | – | – | ✅ | `current_user["id"]` scoping in `/practice/*` |
| Submit own assessments                                   | ✅ | – | – | ✅ | `current_user["id"]` scoping |
| View own progress / reports                              | ✅ | – | – | ✅ | `current_user["id"]` scoping in `/progress/*`, `/reports/*` |
| View another learner's private progress (unassigned)      | ❌ | ❌ | ❌ | ✅ | `require_staff_access_to_learner` (403 if not assigned; admin bypasses) |
| View an assigned learner's progress                       | – | ✅ | ✅ | ✅ | `require_staff_access_to_learner` + `StaffLearnerAssignment` |
| List own assigned learners (`GET /staff/learners`)         | ❌ | ✅ | ✅ | ✅ (empty list; use `/admin/users` instead) | `require_any_role(instructor, trainer, admin)` |
| View learning analytics (assigned learners only)           | – | ✅ | ✅ | ✅ | same as "assigned learner progress" row above |
| Manage users (list/view)                                   | ❌ | ❌ | ❌ | ✅ | `require_role(ADMINISTRATOR)` on `/admin/users*` |
| Manage roles (`PATCH /admin/users/{id}/role`)               | ❌ | ❌ | ❌ | ✅ | `require_role(ADMINISTRATOR)`; blocks demoting the last admin |
| Activate/deactivate users (`PATCH /admin/users/{id}/status`) | ❌ | ❌ | ❌ | ✅ | `require_role(ADMINISTRATOR)`; blocks self-deactivation |
| Create/remove staff↔learner assignments                     | ❌ | ❌ | ❌ | ✅ | `require_role(ADMINISTRATOR)` on `/admin/assignments` |
| Activate/deactivate course availability                     | ❌ | ❌ | ❌ | ⚠️ not yet implemented in Sprint 4 | out of scope this sprint — course CMS is future work (Phase 19 explicitly excludes the full editor) |
| View system-level analytics                                 | ❌ | ❌ | ❌ | ⚠️ not yet implemented | no such endpoint exists yet; not documented as available |
| Change platform security settings                           | ❌ | ❌ | ❌ | ❌ (not exposed via API at all) | no endpoint exists for this in any role |

## Notes

- **Instructor vs. Accessibility Trainer:** every row above is
  identical for the two roles in this sprint. The sprint brief asks
  that they be kept "distinct even if some permissions currently
  overlap" - the distinction is preserved structurally (`User.role` is
  a real, separately-checkable value everywhere; `require_any_role`
  call sites name both roles explicitly rather than collapsing them
  into one "staff" role), it's just that no *implemented* permission
  needs to tell them apart yet. When one does (e.g. a future
  trainer-only "flag for accessibility review" action), it's a one-line
  `require_role(UserRole.accessibility_trainer)` change, not a data
  model change.
- **Administrator "can access administrative platform data":** in this
  sprint this concretely means `GET /admin/users`, `GET
  /admin/users/{id}`, and the ability to view any learner's progress
  without an assignment (bypasses `require_staff_access_to_learner`).
  It does **not** currently mean unrestricted raw database access or an
  endpoint that returns password hashes - no response schema anywhere
  in the codebase includes `password_hash`.
- Rows marked "not yet implemented" are intentionally listed as gaps
  rather than omitted, so this document stays an accurate map of what
  Sprint 4 shipped rather than a wishlist.

## Sprint 7 additions

| Capability | Learner | Instructor | Accessibility Trainer | Administrator |
|---|---|---|---|---|
| View own progress/analytics/recommendations | ✅ | — | — | — |
| View assigned learner's progress/analytics/errors/recommendations | ❌ | ✅ (assigned only) | ✅ (assigned only) | ✅ (any, via `/admin/learners/{id}/analytics/overview`) |
| View assigned learner's needs-attention | ❌ | ✅ (assigned only) | ✅ (assigned only) | via analytics overview |
| Create/read staff notes for a learner | ❌ | ✅ (assigned only) | ✅ (assigned only) | ❌ (not implemented this sprint) |
| Generate/export a learner's report | ✅ (own only) | ✅ (assigned only) | ✅ (assigned only, same endpoints) | ❌ (uses learner analytics view instead) |
| Instructor/trainer dashboard metrics | ❌ | ✅ (own assigned learners only) | ✅ (own assigned learners only, distinct metrics) | ❌ |
| `GET /admin/users`, role/status change | ❌ | ❌ | ❌ | ✅ |
| `GET/POST/DELETE /admin/assignments` | ❌ | ❌ | ❌ | ✅ |
| `POST /admin/courses/{id}`, `/modules/{id}`, `/lessons/{id}` | ❌ | ❌ | ❌ | ✅ (recognition_available always server-computed, never accepted from request) |
| `GET /admin/analytics/platform`, `/difficult-signs` | ❌ | ❌ | ❌ | ✅ |
| `GET /admin/system/status` | ❌ | ❌ | ❌ | ✅ |
| `GET /admin/audit-log` | ❌ | ❌ | ❌ | ✅ (no write route exists for anyone) |

Every row above is enforced by `require_role`/`require_any_role`/
`require_staff_access_to_learner` server-side (see
`app/services/auth_dependency.py`) - the frontend's `RequireRole.jsx`
and role-aware `Sidebar.jsx` navigation are UX conveniences only, per
this document's existing note above.
