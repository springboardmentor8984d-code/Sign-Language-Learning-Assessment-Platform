# Audit Logging

`AuditLog` (`app/database/models.py`) records administrative actions:
`actor_user_id`, `action`, `resource_type`, `resource_id`, `log_metadata`
(JSONB), `created_at`. Never logs passwords or tokens - verified by
inspection of every `AuditLogRepository.record()` call site.

## Actions currently recorded

`USER_ROLE_CHANGED`, `USER_DEACTIVATED`, `USER_ACTIVATED`,
`ASSIGNMENT_CREATED`, `ASSIGNMENT_REMOVED`, `COURSE_UPDATED`,
`COURSE_ACTIVATED`, `COURSE_DEACTIVATED`, `MODULE_UPDATED`, `LESSON_UPDATED`.

## Immutability (Phase 26)

No `PUT`/`PATCH`/`DELETE` route exists for `/admin/audit-log` anywhere
in the codebase - enforced by omission, not a guard that could be
bypassed (verified directly against the FastAPI route table by
`test_audit_log_has_no_write_route`). `AuditLogRepository` itself has
no `update()`/`delete()` method.

## Viewing (`GET /admin/audit-log`)

Administrator-only. Paginated (`page`/`page_size`, max 100/page) with
optional `actor_user_id`/`action` filters - never loads the whole
table into one response.
