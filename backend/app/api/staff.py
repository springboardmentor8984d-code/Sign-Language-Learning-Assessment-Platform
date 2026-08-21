"""
staff.py
----------
Sprint 4 (Phase 17-18) + Sprint 7 (Phases 4-13): Instructor /
Accessibility Trainer routes.

Sprint 4 established the object-level authorization primitive this
entire file depends on: `require_staff_access_to_learner` (see
app/services/auth_dependency.py) resolves to 403 for any
learner_id the caller isn't an active administrator OR an
instructor/trainer with a currently-active StaffLearnerAssignment for
- checked fresh on every request, never cached, so revoking an
assignment denies access on the very next call (Phase 18).

Sprint 7 adds the actual dashboard-supporting endpoints (learner list
with real summaries, needs-attention, staff notes, report generation)
on top of that same authorization primitive - no new authorization
mechanism was introduced, per the sprint's explicit "do not weaken
Sprint 4 authorization" rule.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database.models import UserRole
from app.database.session import get_db
from app.repositories.assignment_repository import AssignmentRepository
from app.repositories.notes_repository import NotesRepository
from app.repositories.profile_repository import ProfileRepository
from app.repositories.user_repository import UserRepository
from app.services.analytics_service import AnalyticsService
from app.services.auth_dependency import require_any_role, require_staff_access_to_learner
from app.services.progress_service import ProgressService
from app.services.report_export_service import ReportExportService

router = APIRouter(tags=["staff"])

_STAFF_ROLES = (UserRole.instructor, UserRole.accessibility_trainer, UserRole.administrator)


def _learner_summary(db: Session, learner) -> dict:
    """Phase 4/9: one real, computed summary row - no placeholder metrics.
    Reuses AnalyticsService/ProfileRepository, never a second formula."""
    analytics = AnalyticsService(db)
    overview = analytics.get_learner_overview(learner.id)
    needs_attention = analytics.get_needs_attention(learner.id)
    profile = ProfileRepository(db).get_by_user_id(learner.id)

    recent = overview.get("total_meaningful_attempts", 0)
    return {
        "id": learner.id,
        "name": learner.name,
        "learning_level": profile.learning_level if profile else None,
        "performance_score": overview["performance_score"]["overall_score"],
        "data_quality": overview["performance_score"]["data_quality"],
        "lesson_completion_score": overview["performance_score"]["components"].get("lesson_completion"),
        "trend": overview["trend_30d"]["direction"],
        "total_meaningful_attempts": recent,
        "needs_attention": needs_attention["needs_attention"],
        "needs_attention_reason_count": len(needs_attention["reasons"]),
    }


@router.get("/staff/dashboard/trainer-metrics")
def get_trainer_dashboard_metrics(
    current_user: dict = Depends(require_any_role(UserRole.accessibility_trainer, UserRole.administrator)),
    db: Session = Depends(get_db),
):
    """
    Phase 8/9: Accessibility Trainer metrics are deliberately DIFFERENT
    from the Instructor dashboard - gesture execution/correction
    patterns/stability, not course-completion/performance-score framing.
    Computed here (not in the frontend, per Phase 5's "no duplicated
    formulas") by aggregating each assigned learner's real error
    patterns (AnalyticsService - Sprint 6, unchanged).
    """
    analytics = AnalyticsService(db)
    learner_ids = AssignmentRepository(db).list_learners_for_staff(current_user["id"])

    quality_scores = []
    category_counts: dict[str, int] = {}
    stability_issue_learners = 0
    repeated_issue_learners = 0
    recent_activity = 0

    for learner_id in learner_ids:
        error_data = analytics.get_learner_error_patterns(learner_id)
        overview = analytics.get_learner_overview(learner_id)

        if overview.get("total_meaningful_attempts", 0) > 0:
            recent_activity += 1

        patterns = error_data.get("error_patterns", [])
        has_repeated = False
        for p in patterns:
            category_counts[p["error_type"]] = category_counts.get(p["error_type"], 0) + p["count"]
            if p["error_type"] == "GESTURE_STABILITY" and p["count"] > 0:
                stability_issue_learners += 1
            if p["count"] >= 3:
                has_repeated = True
        if has_repeated:
            repeated_issue_learners += 1

        avg_q = overview["performance_score"]["components"].get("gesture_accuracy")
        if avg_q is not None:
            quality_scores.append(avg_q)

    frequent_categories = sorted(category_counts.items(), key=lambda kv: kv[1], reverse=True)[:5]

    return {
        "assigned_learners": len(learner_ids),
        "learners_with_repeated_gesture_issues": repeated_issue_learners,
        "average_gesture_quality": round(sum(quality_scores) / len(quality_scores), 2) if quality_scores else None,
        "frequent_correction_categories": [{"category": c, "count": n} for c, n in frequent_categories],
        "learners_with_stability_issues": stability_issue_learners,
        "recent_training_activity": recent_activity,
    }


@router.get("/staff/learners")
def list_my_learners(
    search: str | None = Query(None, description="Case-insensitive match on learner name"),
    needs_attention_only: bool = Query(False),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    current_user: dict = Depends(require_any_role(*_STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    """
    Phase 4: assigned-learner list with real summaries, search, and
    pagination. Administrators get an empty list here (Phase 3's note
    below still applies) - they browse all learners via /admin/users
    instead, which is a platform-wide view, not an "assignment" one.
    """
    learner_ids = AssignmentRepository(db).list_learners_for_staff(current_user["id"])
    user_repo = UserRepository(db)
    learners = [user_repo.get_by_id(lid) for lid in learner_ids]
    learners = [l for l in learners if l is not None]

    if search:
        needle = search.strip().lower()
        learners = [l for l in learners if needle in l.name.lower()]

    summaries = [_learner_summary(db, l) for l in learners]

    if needs_attention_only:
        summaries = [s for s in summaries if s["needs_attention"]]

    total = len(summaries)
    start = (page - 1) * page_size
    page_items = summaries[start:start + page_size]
    return {"learners": page_items, "page": page, "page_size": page_size, "total": total}


@router.get("/staff/dashboard")
def get_staff_dashboard(
    current_user: dict = Depends(require_any_role(*_STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    """
    Phase 3/9: aggregate dashboard metrics computed ONLY over this
    staff member's own assigned learners - never all platform users
    (that's the administrator's /admin/analytics/platform instead).
    """
    learner_ids = AssignmentRepository(db).list_learners_for_staff(current_user["id"])
    user_repo = UserRepository(db)
    learners = [u for u in (user_repo.get_by_id(lid) for lid in learner_ids) if u is not None]
    summaries = [_learner_summary(db, l) for l in learners]

    active = [s for s in summaries if s["total_meaningful_attempts"] > 0]
    scored = [s for s in summaries if s["data_quality"] != "insufficient"]
    avg_performance = round(sum(s["performance_score"] for s in scored) / len(scored), 2) if scored else None
    avg_completion = (
        round(sum(s["lesson_completion_score"] for s in scored if s["lesson_completion_score"] is not None)
              / max(1, len([s for s in scored if s["lesson_completion_score"] is not None])), 2)
        if scored else None
    )
    needing_attention = [s for s in summaries if s["needs_attention"]]

    return {
        "assigned_learners": len(summaries),
        "active_learners": len(active),
        "average_performance_score": avg_performance,
        "average_lesson_completion": avg_completion,
        "learners_needing_attention": len(needing_attention),
        "recent_activity_learner_ids": [s["id"] for s in active],
    }


@router.get("/staff/learners/{learner_id}/progress")
def get_assigned_learner_progress(
    learner_id: str,
    recent_limit: int = 10,
    current_user: dict = Depends(require_staff_access_to_learner),
    db: Session = Depends(get_db),
):
    return ProgressService(db).get_dashboard(learner_id, recent_limit=recent_limit)


@router.get("/staff/learners/{learner_id}/analytics/overview")
def get_assigned_learner_analytics_overview(
    learner_id: str,
    current_user: dict = Depends(require_staff_access_to_learner),
    db: Session = Depends(get_db),
):
    return AnalyticsService(db).get_learner_overview(learner_id)


@router.get("/staff/learners/{learner_id}/analytics/errors")
def get_assigned_learner_error_patterns(
    learner_id: str,
    current_user: dict = Depends(require_staff_access_to_learner),
    db: Session = Depends(get_db),
):
    return AnalyticsService(db).get_learner_error_patterns(learner_id)


@router.get("/staff/learners/{learner_id}/recommendations")
def get_assigned_learner_recommendations(
    learner_id: str,
    current_user: dict = Depends(require_staff_access_to_learner),
    db: Session = Depends(get_db),
):
    return AnalyticsService(db).get_learner_recommendations(learner_id)


@router.get("/staff/learners/{learner_id}/needs-attention")
def get_assigned_learner_needs_attention(
    learner_id: str,
    current_user: dict = Depends(require_staff_access_to_learner),
    db: Session = Depends(get_db),
):
    """Phase 6: explainable - returns reasons, not one arbitrary score."""
    return AnalyticsService(db).get_needs_attention(learner_id)


@router.get("/staff/learners/{learner_id}/report")
def get_assigned_learner_report(
    learner_id: str,
    current_user: dict = Depends(require_staff_access_to_learner),
    db: Session = Depends(get_db),
):
    """Phase 7: the exact same report a learner can generate for
    themselves (ProgressService.get_assessment_report - one source of
    truth), scoped to an authorized learner_id instead of the caller."""
    report = ProgressService(db).get_assessment_report(learner_id)
    if report["total_assessment_attempts"] == 0:
        raise HTTPException(status_code=404, detail="No assessment data found for this learner.")
    return report


@router.post("/staff/learners/{learner_id}/report/export")
def export_assigned_learner_report(
    learner_id: str,
    current_user: dict = Depends(require_staff_access_to_learner),
    db: Session = Depends(get_db),
):
    report = ProgressService(db).get_assessment_report(learner_id)
    if report["total_assessment_attempts"] == 0:
        raise HTTPException(status_code=404, detail="No assessment data found for this learner.")
    # Phase 7: a distinct filename per learner - never overwrites another
    # learner's (or the caller's own) exported report file.
    paths = ReportExportService().export_all(report, prefix=f"staff_report_{learner_id}")
    return {"success": True, "files": paths}


# ---- Phase 13: staff notes - explicitly separate from AI-generated
# recommendations/analytics, provenance always recorded. Staff-only
# visibility (see LearnerStaffNote's docstring in models.py). ----

class StaffNoteCreate(BaseModel):
    note: str = Field(..., min_length=1, max_length=4000)


@router.get("/staff/learners/{learner_id}/notes")
def list_learner_notes(
    learner_id: str,
    current_user: dict = Depends(require_staff_access_to_learner),
    db: Session = Depends(get_db),
):
    notes = NotesRepository(db).list_for_learner(learner_id)
    return [
        {"id": n.id, "author_id": n.author_id, "author_name": n.author.name if n.author else None,
         "author_role": n.author_role, "note": n.note, "created_at": n.created_at.isoformat()}
        for n in notes
    ]


@router.post("/staff/learners/{learner_id}/notes", status_code=201)
def create_learner_note(
    learner_id: str,
    payload: StaffNoteCreate,
    current_user: dict = Depends(require_staff_access_to_learner),
    db: Session = Depends(get_db),
):
    note = NotesRepository(db).create(
        learner_id=learner_id, author_id=current_user["id"], author_role=current_user["role"], note=payload.note,
    )
    db.commit()
    return {"id": note.id, "created_at": note.created_at.isoformat()}
