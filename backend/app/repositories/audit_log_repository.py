"""
audit_log_repository.py
--------------------------
Sprint 7 / Phase 25-27: append-only. There is deliberately no update()
or delete() method on this repository - Phase 26's "audit records must
not be edited/deleted through normal APIs" is enforced by omission
here as well as by there being no PUT/DELETE route in app/api/admin.py.
"""

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.database.models import AuditLog


class AuditLogRepository:
    def __init__(self, db):
        self.db = db

    def record(self, *, actor_user_id: str | None, action: str, resource_type: str,
               resource_id: str | None = None, metadata: dict | None = None) -> AuditLog:
        row = AuditLog(
            actor_user_id=actor_user_id, action=action, resource_type=resource_type,
            resource_id=resource_id, log_metadata=metadata or {},
        )
        self.db.add(row)
        self.db.flush()
        return row

    def list_entries(self, *, actor_user_id: str | None = None, action: str | None = None,
                      page: int = 1, page_size: int = 20) -> tuple[list[AuditLog], int]:
        """Phase 27: bounded, paginated - never the whole table at once."""
        stmt = select(AuditLog).options(selectinload(AuditLog.actor))
        count_stmt = select(AuditLog)
        if actor_user_id:
            stmt = stmt.where(AuditLog.actor_user_id == actor_user_id)
            count_stmt = count_stmt.where(AuditLog.actor_user_id == actor_user_id)
        if action:
            stmt = stmt.where(AuditLog.action == action)
            count_stmt = count_stmt.where(AuditLog.action == action)

        total = len(self.db.execute(count_stmt).scalars().all())
        stmt = stmt.order_by(AuditLog.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        return list(self.db.execute(stmt).scalars().all()), total
