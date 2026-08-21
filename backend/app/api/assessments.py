"""
assessments.py (API router)
------------------------------
Sprint 8 / Phase 5-16, 32-34: learner-facing formal assessment
endpoints. Every route is scoped to `current_user["id"]` - ownership
is enforced inside `FormalAssessmentService` (404, not 403, for
another learner's attempt - see Phase 48).
"""

import cv2
import numpy as np
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.repositories.assessment_definition_repository import AssessmentDefinitionRepository
from app.services.auth_dependency import get_current_active_user
from app.services.formal_assessment_service import FormalAssessmentError, FormalAssessmentService

router = APIRouter(prefix="/assessments", tags=["formal-assessments"])


def _raise(e: FormalAssessmentError):
    raise HTTPException(status_code=e.status_code, detail=str(e))


@router.get("/for-course/{course_id}")
def list_assessments_for_course(course_id: str, db: Session = Depends(get_db), current_user: dict = Depends(get_current_active_user)):
    """
    Phase 32-33: the learner-facing discovery endpoint - "which formal
    assessment(s), if any, exist for this course" so the frontend can
    show a 'Final Assessment' entry point without already knowing an
    assessment_id. Active assessments only; same safe fields as
    get_assessment_info below (no answer-key information).
    """
    definitions = AssessmentDefinitionRepository(db).list_for_course(course_id, active_only=True)
    return {
        "assessments": [
            {
                "id": d.id, "title": d.title, "description": d.description,
                "item_count": len(d.items), "passing_score": d.passing_score,
                "max_attempts": d.max_attempts, "time_limit_seconds": d.time_limit_seconds,
            }
            for d in definitions
        ]
    }


@router.get("/{assessment_id}")
def get_assessment_info(assessment_id: str, db: Session = Depends(get_db), current_user: dict = Depends(get_current_active_user)):
    """
    Phase 33: instructions shown before starting - item count, time
    limit, passing score, attempt limit. No answer-key information.
    """
    definition = AssessmentDefinitionRepository(db).get(assessment_id)
    if definition is None or not definition.is_active:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    return {
        "id": definition.id, "title": definition.title, "description": definition.description,
        "course_id": definition.course_id, "item_count": len(definition.items),
        "passing_score": definition.passing_score, "max_attempts": definition.max_attempts,
        "time_limit_seconds": definition.time_limit_seconds,
    }


@router.post("/{assessment_id}/attempts")
def start_attempt(assessment_id: str, db: Session = Depends(get_db), current_user: dict = Depends(get_current_active_user)):
    """Phase 5: backend-validated, backend-created attempt. The client
    never supplies an attempt id or any trusted field here."""
    service = FormalAssessmentService(db)
    try:
        return service.start_attempt(current_user["id"], assessment_id)
    except FormalAssessmentError as e:
        _raise(e)


@router.get("/{assessment_id}/attempts")
def list_attempts(assessment_id: str, db: Session = Depends(get_db), current_user: dict = Depends(get_current_active_user)):
    """Phase 14: attempt history for this learner."""
    return {"attempts": FormalAssessmentService(db).list_attempts(current_user["id"], assessment_id)}


@router.get("/attempts/{attempt_id}")
def get_attempt(attempt_id: str, db: Session = Depends(get_db), current_user: dict = Depends(get_current_active_user)):
    service = FormalAssessmentService(db)
    try:
        return service.get_attempt_result(current_user["id"], attempt_id)
    except FormalAssessmentError as e:
        _raise(e)


@router.post("/attempts/{attempt_id}/items/{item_id}/start")
def start_item(attempt_id: str, item_id: int, db: Session = Depends(get_db), current_user: dict = Depends(get_current_active_user)):
    """Phase 7: opens the same in-memory temporal-stability session
    practice uses, namespaced separately (Phase 1)."""
    service = FormalAssessmentService(db)
    try:
        service.start_item_capture(current_user["id"], attempt_id, item_id)
        return {"status": "capture_ready"}
    except FormalAssessmentError as e:
        _raise(e)


@router.post("/attempts/{attempt_id}/items/{item_id}/live-frame")
async def item_live_frame(
    attempt_id: str, item_id: int, file: UploadFile = File(...),
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_active_user),
):
    """Phase 7-8: identical pipeline to practice's live-frame endpoint;
    response is already the Phase 8 minimal-feedback shape."""
    service = FormalAssessmentService(db)
    image_bytes = await file.read()
    np_array = np.frombuffer(image_bytes, dtype=np.uint8)
    frame = cv2.imdecode(np_array, cv2.IMREAD_COLOR)
    if frame is None:
        raise HTTPException(status_code=422, detail="Could not decode the uploaded frame.")
    try:
        return await run_in_threadpool(service.process_item_live_frame, current_user["id"], attempt_id, item_id, frame)
    except FormalAssessmentError as e:
        _raise(e)


@router.post("/attempts/{attempt_id}/items/{item_id}/submit")
async def submit_item(
    attempt_id: str, item_id: int, file: UploadFile = File(...),
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_active_user),
):
    """
    Phase 9-11: the trusted scoring path. The request contains ONLY the
    image file - `predicted_gesture`/`confidence`/`gesture_quality_score`/
    `item_score` are never accepted as input fields (there is no schema
    field for any of them - see Phase 47's security test).
    """
    service = FormalAssessmentService(db)
    image_bytes = await file.read()
    try:
        return await run_in_threadpool(service.submit_item, current_user["id"], attempt_id, item_id, image_bytes)
    except FormalAssessmentError as e:
        _raise(e)


@router.post("/attempts/{attempt_id}/submit")
def submit_attempt(attempt_id: str, db: Session = Depends(get_db), current_user: dict = Depends(get_current_active_user)):
    """
    Phase 9, 12-13: server-calculated final score and pass/fail. The
    request body is empty - there is no field for a client to submit a
    score, and none would be read if there were.
    """
    service = FormalAssessmentService(db)
    try:
        return service.submit_attempt(current_user["id"], attempt_id)
    except FormalAssessmentError as e:
        _raise(e)
