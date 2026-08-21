import json
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session
import cv2
import numpy as np

from app.ai.ml.inference import realtime_pipeline
from app.content.course_service import CourseService
from app.content.lesson_service import LessonService
from app.database.session import get_db
from app.schemas.attempt import AttemptResponse
from app.schemas.session import SessionResponse
from app.services.assessment_service import AssessmentService
from app.services.auth_dependency import get_current_user
from app.services.exceptions import NoHandDetectedError
from app.services.gesture_service import GestureService
from app.services.progress_service import ProgressService
from app.services.session_service import SessionService

router = APIRouter()

# Ghost-skeleton reference shapes for the Practice page: one normalized
# 21-point hand shape per static letter, computed OFFLINE (not on this
# request path) from real dataset photos via MediaPipe - wrist-relative,
# rotation-aligned, and scale-normalized so it's a pure SHAPE, not tied
# to any particular photo's framing. Never hand-authored/guessed data.
# Motion signs (J, Z) have no entry by design (see alphabet_content.py -
# there's no static shape for a traced-motion letter).
_REFERENCE_LANDMARKS_PATH = Path(__file__).resolve().parents[1] / "ai" / "ml" / "inference" / "reference_landmarks.json"
_reference_landmarks_cache: dict | None = None


def _load_reference_landmarks() -> dict:
    global _reference_landmarks_cache
    if _reference_landmarks_cache is None:
        if _REFERENCE_LANDMARKS_PATH.exists():
            with open(_REFERENCE_LANDMARKS_PATH) as f:
                _reference_landmarks_cache = json.load(f)
        else:
            _reference_landmarks_cache = {}
    return _reference_landmarks_cache


def _build_assessment_service(db: Session) -> AssessmentService:
    """One set of request-scoped services per call, all sharing the same
    db Session/transaction - see AssessmentService's docstring for why
    that matters for the submit_attempt transaction (Phase 12)."""
    return AssessmentService(
        db, SessionService(db), GestureService(), LessonService(db), ProgressService(db),
    )


@router.post("/practice/start")
def start_practice(
    lesson_id: int, current_user: dict = Depends(get_current_user), db: Session = Depends(get_db)
) -> dict:
    """
    Phase 9: practice capability is checked BEFORE a session is
    created. For a lesson that genuinely can't be AI-assessed right
    now (not found, dynamic/motion sign, or a static sign the current
    model doesn't have a class for), this returns a normal 200 with a
    structured `{"practice_available": false, "reason": ..., "message": ...}`
    body - never a 500, and never a session that would immediately be
    unusable.
    """
    capability = CourseService(db).get_practice_capability(lesson_id)
    if not capability.practice_available:
        return capability.model_dump()

    assessment_service = _build_assessment_service(db)
    session = assessment_service.start_practice(current_user["id"], lesson_id)
    realtime_pipeline.create_session(session.session_id)  # in-memory only - temporal buffer + stability tracker
    return session.model_dump()


@router.get("/practice/reference-landmarks/{sign}")
def get_reference_landmarks(sign: str) -> dict:
    """
    Ghost-skeleton target shape for the Practice camera overlay - see
    _REFERENCE_LANDMARKS_PATH docstring above for where this data comes
    from. Returns `{"sign": ..., "landmarks": null}` (not a 404) for a
    motion sign or any sign without an entry - the frontend already
    treats a missing ghost as a normal, unremarkable case, so this
    stays a plain 200 rather than something the frontend needs to
    special-case as an error.
    """
    data = _load_reference_landmarks()
    landmarks = data.get(sign.upper())
    return {"sign": sign.upper(), "landmarks": landmarks}


@router.post("/practice/{session_id}/live-frame")
async def process_live_frame(session_id: str, file: UploadFile = File(...),
                              current_user: dict = Depends(get_current_user)) -> dict:
    """
    Real-Time Gesture Processing Pipeline. Continuous frame capture ->
    pose & hand detection -> landmark extraction -> frame validation ->
    temporal buffer -> stable gesture detection -> inference engine ->
    this structured response. Phase 13: entirely in-memory
    (realtime_pipeline._sessions) - no database access on this
    high-frequency path at all.
    """
    rt_session = realtime_pipeline.get_session(session_id)
    if rt_session is None:
        raise HTTPException(status_code=404, detail=f"No active real-time session for {session_id}")

    image_bytes = await file.read()
    np_array = np.frombuffer(image_bytes, dtype=np.uint8)
    frame = cv2.imdecode(np_array, cv2.IMREAD_COLOR)
    if frame is None:
        raise HTTPException(status_code=422, detail="Could not decode the uploaded frame.")

    # Phase 5.4/concurrency (Sprint 1): process_frame() runs MediaPipe +
    # model inference, which is CPU-bound. run_in_threadpool moves it off
    # the event loop so it doesn't block other requests.
    result = await run_in_threadpool(rt_session.process_frame, frame)
    return result.to_dict()


@router.post("/practice/{session_id}/attempt", response_model=AttemptResponse)
async def submit_attempt(session_id: str, file: UploadFile = File(...),
                          current_user: dict = Depends(get_current_user),
                          db: Session = Depends(get_db)) -> AttemptResponse:
    assessment_service = _build_assessment_service(db)
    if assessment_service.session_service.get_session(session_id) is None:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    image_bytes = await file.read()
    try:
        return await run_in_threadpool(
            assessment_service.submit_attempt, session_id, current_user["id"], image_bytes
        )
    except NoHandDetectedError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.post("/practice/{session_id}/end", response_model=SessionResponse)
def end_practice(session_id: str, current_user: dict = Depends(get_current_user),
                  db: Session = Depends(get_db)) -> SessionResponse:
    assessment_service = _build_assessment_service(db)
    if assessment_service.session_service.get_session(session_id) is None:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    realtime_pipeline.remove_session(session_id)
    return assessment_service.end_practice(session_id)


@router.get("/practice/{session_id}/review")
def get_practice_review(session_id: str, current_user: dict = Depends(get_current_user),
                         db: Session = Depends(get_db)) -> dict:
    session_service = SessionService(db)
    if session_service.get_session(session_id) is None:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    return ProgressService(db).get_session_review(current_user["id"], session_id)