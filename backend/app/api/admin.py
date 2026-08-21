"""
admin.py
----------
Sprint 4 / Phase 15: administrator-only user management. Every route
here depends on `require_role(UserRole.ADMINISTRATOR)` - see
app/services/auth_dependency.py. Password hashes are never included in
any response (AdminUserSummary has no such field).
"""

import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.models import UserRole
from app.database.session import get_db
from app.repositories.assignment_repository import AssignmentRepository
from app.repositories.audit_log_repository import AuditLogRepository
from app.repositories.refresh_token_repository import RefreshTokenRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    AdminRoleUpdateRequest,
    AdminStatusUpdateRequest,
    AdminUserListResponse,
    AdminUserSummary,
    AssignmentCreateRequest,
)
from app.services.auth_dependency import require_role

router = APIRouter(prefix="/admin", tags=["admin"])

security_logger = logging.getLogger("security_events")


def _to_summary(user) -> AdminUserSummary:
    return AdminUserSummary(
        id=user.id, name=user.name, email=user.email,
        role=user.role.value if hasattr(user.role, "value") else user.role,
        is_active=user.is_active, created_at=user.created_at,
    )


@router.get("/users", response_model=AdminUserListResponse, dependencies=[Depends(require_role(UserRole.administrator))])
def list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    role: UserRole | None = Query(None),
    db: Session = Depends(get_db),
):
    users, total = UserRepository(db).list_users(page=page, page_size=page_size, role=role)
    return AdminUserListResponse(
        users=[_to_summary(u) for u in users], page=page, page_size=page_size, total=total,
    )


@router.get("/users/{user_id}", response_model=AdminUserSummary, dependencies=[Depends(require_role(UserRole.administrator))])
def get_user(user_id: str, db: Session = Depends(get_db)):
    user = UserRepository(db).get_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail=f"User '{user_id}' not found.")
    return _to_summary(user)


@router.patch("/users/{user_id}/role", response_model=AdminUserSummary)
def update_user_role(
    user_id: str,
    payload: AdminRoleUpdateRequest,
    current_user: dict = Depends(require_role(UserRole.administrator)),
    db: Session = Depends(get_db),
):
    repo = UserRepository(db)
    user = repo.get_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail=f"User '{user_id}' not found.")

    # Guard against an administrator locking themselves (or the last
    # administrator) out of the admin role entirely, which would leave
    # the platform with no one able to manage users/roles at all.
    if user.id == current_user["id"] and payload.role != UserRole.administrator:
        if UserRepository(db).count_administrators() <= 1:
            raise HTTPException(
                status_code=409,
                detail="Cannot remove the last remaining administrator's role.",
            )

    previous_role = user.role.value if hasattr(user.role, "value") else user.role
    repo.update_role(user, payload.role)
    AuditLogRepository(db).record(
        actor_user_id=current_user["id"], action="USER_ROLE_CHANGED", resource_type="user",
        resource_id=user.id, metadata={"previous_role": previous_role, "new_role": payload.role.value},
    )
    db.commit()
    security_logger.info(
        "security_event=role_change user_id=%s previous_role=%s new_role=%s changed_by=%s",
        user.id, previous_role, payload.role.value, current_user["id"],
    )
    return _to_summary(user)


@router.patch("/users/{user_id}/status", response_model=AdminUserSummary)
def update_user_status(
    user_id: str,
    payload: AdminStatusUpdateRequest,
    current_user: dict = Depends(require_role(UserRole.administrator)),
    db: Session = Depends(get_db),
):
    repo = UserRepository(db)
    user = repo.get_by_id(user_id)
    if user is None:
        raise HTTPException(status_code=404, detail=f"User '{user_id}' not found.")

    if user.id == current_user["id"] and not payload.is_active:
        raise HTTPException(status_code=409, detail="You cannot deactivate your own account.")

    repo.update_active_status(user, payload.is_active)
    if not payload.is_active:
        # Phase 14: a deactivated account's existing refresh sessions
        # must not be usable to obtain new access tokens.
        revoked = RefreshTokenRepository(db).revoke_all_for_user(user.id)
        security_logger.info(
            "security_event=account_deactivated user_id=%s sessions_revoked=%s changed_by=%s",
            user.id, revoked, current_user["id"],
        )
        AuditLogRepository(db).record(
            actor_user_id=current_user["id"], action="USER_DEACTIVATED", resource_type="user",
            resource_id=user.id, metadata={"sessions_revoked": revoked},
        )
    else:
        security_logger.info("security_event=account_activated user_id=%s changed_by=%s", user.id, current_user["id"])
        AuditLogRepository(db).record(
            actor_user_id=current_user["id"], action="USER_ACTIVATED", resource_type="user", resource_id=user.id,
        )

    db.commit()
    return _to_summary(user)


# ---- Phase 17-18: administrator manages instructor/trainer <-> learner assignments ----

@router.post("/assignments", status_code=201, dependencies=[Depends(require_role(UserRole.administrator))])
def create_assignment(
    payload: AssignmentCreateRequest,
    current_user: dict = Depends(require_role(UserRole.administrator)),
    db: Session = Depends(get_db),
):
    repo = UserRepository(db)
    staff = repo.get_by_id(payload.staff_user_id)
    learner = repo.get_by_id(payload.learner_user_id)
    if staff is None or learner is None:
        raise HTTPException(status_code=404, detail="Staff user or learner user not found.")
    if staff.role.value not in (UserRole.instructor.value, UserRole.accessibility_trainer.value):
        raise HTTPException(status_code=400, detail="Assigned staff_user_id must be an instructor or accessibility_trainer.")
    if learner.role.value != UserRole.learner.value:
        raise HTTPException(status_code=400, detail="Assigned learner_user_id must be a learner.")

    assignment = AssignmentRepository(db).create(staff_user_id=payload.staff_user_id, learner_user_id=payload.learner_user_id)
    AuditLogRepository(db).record(
        actor_user_id=current_user["id"], action="ASSIGNMENT_CREATED", resource_type="staff_learner_assignment",
        resource_id=str(assignment.id), metadata={"staff_user_id": payload.staff_user_id, "learner_user_id": payload.learner_user_id},
    )
    db.commit()
    return {"id": assignment.id, "staff_user_id": assignment.staff_user_id, "learner_user_id": assignment.learner_user_id}


@router.delete("/assignments", status_code=204, dependencies=[Depends(require_role(UserRole.administrator))])
def remove_assignment(
    payload: AssignmentCreateRequest,
    current_user: dict = Depends(require_role(UserRole.administrator)),
    db: Session = Depends(get_db),
):
    found = AssignmentRepository(db).deactivate(payload.staff_user_id, payload.learner_user_id)
    if not found:
        raise HTTPException(status_code=404, detail="Assignment not found.")
    AuditLogRepository(db).record(
        actor_user_id=current_user["id"], action="ASSIGNMENT_REMOVED", resource_type="staff_learner_assignment",
        metadata={"staff_user_id": payload.staff_user_id, "learner_user_id": payload.learner_user_id},
    )
    db.commit()
    return None


@router.get("/assignments", dependencies=[Depends(require_role(UserRole.administrator))])
def list_assignments(db: Session = Depends(get_db)):
    """Phase 17: view current assignments - reasonably small table, no pagination needed yet."""
    from sqlalchemy import select
    from app.database.models import StaffLearnerAssignment
    rows = db.execute(
        select(StaffLearnerAssignment).where(StaffLearnerAssignment.is_active.is_(True))
    ).scalars().all()
    user_repo = UserRepository(db)
    result = []
    for row in rows:
        staff = user_repo.get_by_id(row.staff_user_id)
        learner = user_repo.get_by_id(row.learner_user_id)
        result.append({
            "id": row.id, "staff_user_id": row.staff_user_id,
            "staff_name": staff.name if staff else None, "staff_role": staff.role.value if staff else None,
            "learner_user_id": row.learner_user_id, "learner_name": learner.name if learner else None,
        })
    return result


# ---- Sprint 6 / Phase 24: administrator platform-level analytics access ----
# Administrators are not "assigned" to learners (see staff.py's
# /staff/learners, which is empty for an admin) - their access to any
# learner's analytics goes through this admin-only route instead,
# reusing the exact same AnalyticsService methods instructor/trainer
# routes use (Phase 25's reusable service methods), just under a
# different RBAC dependency.

@router.get("/learners/{user_id}/analytics/overview", dependencies=[Depends(require_role(UserRole.administrator))])
def get_learner_analytics_overview_admin(user_id: str, db: Session = Depends(get_db)):
    from app.services.analytics_service import AnalyticsService

    if UserRepository(db).get_by_id(user_id) is None:
        raise HTTPException(status_code=404, detail=f"User '{user_id}' not found.")
    return AnalyticsService(db).get_learner_overview(user_id)


# ---- Phase 19-21: course management foundation ----
# Reuses CourseRepository.upsert_* (already idempotent create-or-update,
# from Sprint 2/3's seed script) - not a second CRUD implementation.
# Phase 21's critical rule: recognition_available/model_label are NEVER
# accepted from the request body here - they're always recomputed from
# the real model's capability via recognition_support, exactly like the
# seed script does, so a CMS edit can never claim AI support that doesn't
# genuinely exist.

class AdminCourseUpsert(BaseModel):
    slug: str
    title: str
    description: str = ""
    category: str
    difficulty: str
    estimated_duration: str = ""
    is_active: bool = True


class AdminModuleUpsert(BaseModel):
    course_id: str
    title: str
    description: str = ""
    display_order: int


class AdminLessonUpsert(BaseModel):
    module_id: str
    slug: str
    sign: str
    title: str
    description: str = ""
    meaning: str = ""
    instructions: list[str] = []
    difficulty: str
    content_type: str = "fingerspelling_letter"
    recognition_mode: str  # "static" | "dynamic" - an educational/linguistic fact the admin DOES set...
    display_order: int
    is_active: bool = True
    learning_objectives: list[dict] = []
    expected_fingers: dict = {}
    image_url: str | None = None
    video_url: str | None = None
    # ...but recognition_available/model_label/practice_enabled are deliberately
    # NOT accepted here - see the module comment above.


@router.get("/courses", dependencies=[Depends(require_role(UserRole.administrator))])
def admin_list_courses(db: Session = Depends(get_db)):
    """Unlike the public /courses endpoint, this returns inactive courses too."""
    from app.repositories.course_repository import CourseRepository
    courses = CourseRepository(db).list_courses()
    return [{"id": c.id, "slug": c.slug, "title": c.title, "category": c.category,
             "is_active": c.is_active, "module_count": len(c.modules)} for c in courses]


@router.post("/courses/{course_id}", dependencies=[Depends(require_role(UserRole.administrator))])
def admin_upsert_course(
    course_id: str, payload: AdminCourseUpsert,
    current_user: dict = Depends(require_role(UserRole.administrator)), db: Session = Depends(get_db),
):
    from app.repositories.course_repository import CourseRepository
    course = CourseRepository(db).upsert_course(course_id, **payload.model_dump(), learning_objectives=[])
    AuditLogRepository(db).record(
        actor_user_id=current_user["id"], action="COURSE_UPDATED", resource_type="course", resource_id=course_id,
    )
    db.commit()
    return {"id": course.id, "title": course.title, "is_active": course.is_active}


@router.patch("/courses/{course_id}/status", dependencies=[Depends(require_role(UserRole.administrator))])
def admin_set_course_status(
    course_id: str, is_active: bool,
    current_user: dict = Depends(require_role(UserRole.administrator)), db: Session = Depends(get_db),
):
    from app.repositories.course_repository import CourseRepository
    repo = CourseRepository(db)
    if repo.get_course(course_id) is None:
        raise HTTPException(status_code=404, detail=f"Course '{course_id}' not found.")
    course = repo.upsert_course(course_id, is_active=is_active)
    AuditLogRepository(db).record(
        actor_user_id=current_user["id"], action="COURSE_DEACTIVATED" if not is_active else "COURSE_ACTIVATED",
        resource_type="course", resource_id=course_id,
    )
    db.commit()
    return {"id": course.id, "is_active": course.is_active}


@router.post("/modules/{module_id}", dependencies=[Depends(require_role(UserRole.administrator))])
def admin_upsert_module(
    module_id: str, payload: AdminModuleUpsert,
    current_user: dict = Depends(require_role(UserRole.administrator)), db: Session = Depends(get_db),
):
    from app.repositories.course_repository import CourseRepository
    module = CourseRepository(db).upsert_module(module_id, **payload.model_dump())
    AuditLogRepository(db).record(
        actor_user_id=current_user["id"], action="MODULE_UPDATED", resource_type="course_module", resource_id=module_id,
    )
    db.commit()
    return {"id": module.id, "title": module.title}


@router.post("/lessons/{lesson_id}", dependencies=[Depends(require_role(UserRole.administrator))])
def admin_upsert_lesson(
    lesson_id: int, payload: AdminLessonUpsert,
    current_user: dict = Depends(require_role(UserRole.administrator)), db: Session = Depends(get_db),
):
    """Phase 21: recognition_available/model_label/practice_enabled are
    computed here from the real model, never taken from the request."""
    from app.ai.assessment.reference_profiles import get_profile
    from app.content.recognition_support import is_recognition_available
    from app.repositories.course_repository import CourseRepository

    recognition_available = is_recognition_available(payload.sign, payload.recognition_mode)
    fields = payload.model_dump()
    fields["recognition_available"] = recognition_available
    fields["model_label"] = payload.sign if recognition_available else None
    fields["practice_enabled"] = payload.recognition_mode == "static"
    fields["media_available"] = bool(payload.image_url or payload.video_url)

    lesson = CourseRepository(db).upsert_lesson(lesson_id, **fields)
    AuditLogRepository(db).record(
        actor_user_id=current_user["id"], action="LESSON_UPDATED", resource_type="lesson", resource_id=str(lesson_id),
    )
    db.commit()
    return {"id": lesson.id, "sign": lesson.sign, "recognition_available": lesson.recognition_available}


# ---- Phase 22-23: platform-level aggregate analytics ----

@router.get("/analytics/platform", dependencies=[Depends(require_role(UserRole.administrator))])
def get_platform_analytics(db: Session = Depends(get_db)):
    from app.services.platform_analytics_service import PlatformAnalyticsService
    return PlatformAnalyticsService(db).get_platform_overview()


@router.get("/analytics/difficult-signs", dependencies=[Depends(require_role(UserRole.administrator))])
def get_platform_difficult_signs(min_samples: int = Query(5, ge=1), db: Session = Depends(get_db)):
    from app.services.platform_analytics_service import PlatformAnalyticsService
    return PlatformAnalyticsService(db).get_difficult_signs(min_samples=min_samples)


# ---- Phase 24: system status ----

@router.get("/system/status", dependencies=[Depends(require_role(UserRole.administrator))])
def get_system_status(db: Session = Depends(get_db)):
    from app.ai.assessment.assessment_engine import ENGINE_VERSION
    from app.ai.assessment.reference_profiles import get_profile_version
    from app.ai.ml.inference.model_loader import load_latest_model
    from app.database.session import check_database_connection

    model, model_version = load_latest_model()
    return {
        "api_status": "running",
        "database": "connected" if check_database_connection() else "unreachable",
        "ai_engine_loaded": model is not None,
        "model_version": model_version,
        "assessment_engine_version": ENGINE_VERSION,
        "reference_profile_version": get_profile_version(),
    }
    # Deliberately excluded (Phase 24): DATABASE_URL, SECRET_KEY, any
    # environment variable, filesystem paths - see docs/admin_dashboard.md.


# ---- Phase 27: audit log view ----

@router.get("/audit-log", dependencies=[Depends(require_role(UserRole.administrator))])
def get_audit_log(
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    actor_user_id: str | None = Query(None), action: str | None = Query(None),
    db: Session = Depends(get_db),
):
    entries, total = AuditLogRepository(db).list_entries(
        actor_user_id=actor_user_id, action=action, page=page, page_size=page_size,
    )
    return {
        "entries": [
            {"id": e.id, "actor_user_id": e.actor_user_id, "actor_name": e.actor.name if e.actor else None,
             "action": e.action, "resource_type": e.resource_type, "resource_id": e.resource_id,
             "metadata": e.log_metadata, "created_at": e.created_at.isoformat()}
            for e in entries
        ],
        "page": page, "page_size": page_size, "total": total,
    }
    # No PUT/DELETE route exists for this resource anywhere in this file (Phase 26).


# =============================================================================
# Sprint 8 / Phase 37-39: formal assessment management + certificate revocation
# =============================================================================
# Same pattern as every route above: require_role(UserRole.administrator),
# AuditLogRepository.record() for every mutating action.

from pydantic import BaseModel as _BaseModel

from app.services.certification_service import CertificationError, CertificationService
from app.services.formal_assessment_admin_service import FormalAssessmentAdminError, FormalAssessmentAdminService


class AssessmentDefinitionCreateRequest(_BaseModel):
    course_id: str
    title: str
    description: str = ""
    passing_score: float = 70.0
    max_attempts: int | None = None
    time_limit_seconds: int | None = None


class AssessmentDefinitionUpdateRequest(_BaseModel):
    title: str | None = None
    description: str | None = None
    passing_score: float | None = None
    max_attempts: int | None = None
    time_limit_seconds: int | None = None


class AssessmentItemCreateRequest(_BaseModel):
    lesson_id: int
    weight: float = 1.0
    is_required: bool = True


class ActiveStatusRequest(_BaseModel):
    is_active: bool


class RevokeCertificateRequest(_BaseModel):
    reason: str


def _raise_admin(e: FormalAssessmentAdminError):
    raise HTTPException(status_code=e.status_code, detail=str(e))


def _raise_cert(e: CertificationError):
    raise HTTPException(status_code=e.status_code, detail=str(e))


@router.get("/assessments", dependencies=[Depends(require_role(UserRole.administrator))])
def admin_list_assessments(
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100), db: Session = Depends(get_db),
):
    rows, total = FormalAssessmentAdminService(db).list_all(page=page, page_size=page_size)
    return {"assessments": rows, "page": page, "page_size": page_size, "total": total}


@router.get("/assessments/{assessment_id}", dependencies=[Depends(require_role(UserRole.administrator))])
def admin_get_assessment(assessment_id: str, db: Session = Depends(get_db)):
    try:
        return FormalAssessmentAdminService(db).get(assessment_id)
    except FormalAssessmentAdminError as e:
        _raise_admin(e)


@router.post("/assessments", status_code=201)
def admin_create_assessment(
    payload: AssessmentDefinitionCreateRequest,
    current_user: dict = Depends(require_role(UserRole.administrator)), db: Session = Depends(get_db),
):
    try:
        definition = FormalAssessmentAdminService(db).create_definition(**payload.model_dump())
    except FormalAssessmentAdminError as e:
        _raise_admin(e)
    AuditLogRepository(db).record(
        actor_user_id=current_user["id"], action="ASSESSMENT_CREATED", resource_type="assessment_definition",
        resource_id=definition["id"], metadata={"course_id": definition["course_id"], "title": definition["title"]},
    )
    db.commit()
    return definition


@router.patch("/assessments/{assessment_id}")
def admin_update_assessment(
    assessment_id: str, payload: AssessmentDefinitionUpdateRequest,
    current_user: dict = Depends(require_role(UserRole.administrator)), db: Session = Depends(get_db),
):
    try:
        definition = FormalAssessmentAdminService(db).update_definition(
            assessment_id, **{k: v for k, v in payload.model_dump().items() if v is not None}
        )
    except FormalAssessmentAdminError as e:
        _raise_admin(e)
    AuditLogRepository(db).record(
        actor_user_id=current_user["id"], action="ASSESSMENT_UPDATED", resource_type="assessment_definition",
        resource_id=assessment_id, metadata=payload.model_dump(exclude_none=True),
    )
    db.commit()
    return definition


@router.patch("/assessments/{assessment_id}/status")
def admin_set_assessment_status(
    assessment_id: str, payload: ActiveStatusRequest,
    current_user: dict = Depends(require_role(UserRole.administrator)), db: Session = Depends(get_db),
):
    try:
        definition = FormalAssessmentAdminService(db).set_active(assessment_id, payload.is_active)
    except FormalAssessmentAdminError as e:
        _raise_admin(e)
    AuditLogRepository(db).record(
        actor_user_id=current_user["id"], action="ASSESSMENT_ACTIVATED", resource_type="assessment_definition",
        resource_id=assessment_id, metadata={"is_active": payload.is_active},
    )
    db.commit()
    return definition


@router.post("/assessments/{assessment_id}/items", status_code=201)
def admin_add_assessment_item(
    assessment_id: str, payload: AssessmentItemCreateRequest,
    current_user: dict = Depends(require_role(UserRole.administrator)), db: Session = Depends(get_db),
):
    try:
        item = FormalAssessmentAdminService(db).add_item(assessment_id, **payload.model_dump())
    except FormalAssessmentAdminError as e:
        _raise_admin(e)
    AuditLogRepository(db).record(
        actor_user_id=current_user["id"], action="ASSESSMENT_UPDATED", resource_type="assessment_item",
        resource_id=str(item["id"]), metadata={"assessment_id": assessment_id, "lesson_id": item["lesson_id"]},
    )
    db.commit()
    return item


@router.delete("/assessments/{assessment_id}/items/{item_id}", status_code=204)
def admin_remove_assessment_item(
    assessment_id: str, item_id: int,
    current_user: dict = Depends(require_role(UserRole.administrator)), db: Session = Depends(get_db),
):
    try:
        FormalAssessmentAdminService(db).remove_item(assessment_id, item_id)
    except FormalAssessmentAdminError as e:
        _raise_admin(e)
    AuditLogRepository(db).record(
        actor_user_id=current_user["id"], action="ASSESSMENT_UPDATED", resource_type="assessment_item",
        resource_id=str(item_id), metadata={"assessment_id": assessment_id, "removed": True},
    )
    db.commit()
    return None


@router.get("/certificates", dependencies=[Depends(require_role(UserRole.administrator))])
def admin_list_certificates(
    page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
    status: str | None = Query(None), db: Session = Depends(get_db),
):
    from app.repositories.certificate_repository import CertificateRepository

    rows, total = CertificateRepository(db).list_all(page=page, page_size=page_size, status=status)
    return {
        "certificates": [CertificationService._to_dict(c) for c in rows],
        "page": page, "page_size": page_size, "total": total,
    }


@router.post("/certificates/{certificate_id}/revoke")
def admin_revoke_certificate(
    certificate_id: str, payload: RevokeCertificateRequest,
    current_user: dict = Depends(require_role(UserRole.administrator)), db: Session = Depends(get_db),
):
    """Phase 30: only an administrator may revoke; a reason is required
    and persisted, along with which admin did it and when."""
    try:
        certificate = CertificationService(db).revoke(
            certificate_id, actor_user_id=current_user["id"], reason=payload.reason
        )
    except CertificationError as e:
        _raise_cert(e)
    AuditLogRepository(db).record(
        actor_user_id=current_user["id"], action="CERTIFICATE_REVOKED", resource_type="certificate",
        resource_id=certificate_id, metadata={"reason": payload.reason},
    )
    db.commit()
    return certificate
