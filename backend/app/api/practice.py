from fastapi import APIRouter, HTTPException, Query, File, UploadFile
from pydantic import BaseModel

from app.content.lesson_service import LessonService
from app.services.session_service import SessionService
from app.services.gesture_service import GestureService
from app.services.assessment_service import AssessmentService
from app.schemas.practice import StartPracticeResponse, AttemptResponse, EndPracticeResponse
from app.schemas.prediction import PredictionResponse

router = APIRouter()

_lesson_service = LessonService()
_session_service = SessionService()
_gesture_service = GestureService()
assessment_service = AssessmentService(_lesson_service, _session_service, _gesture_service)


class AttemptRequest(BaseModel):
    student_id: str
    predicted_class: str
    is_correct: bool
    confidence: float
    inference_time_ms: float


@router.post("/practice/start/{lesson_id}", response_model=StartPracticeResponse)
def start_practice(
    lesson_id: int,
    student_id: str = Query(...),
    auto_next: bool = Query(default=True)
):
    """User selects a lesson and clicks Practice - starts a session."""
    result = assessment_service.start_practice(lesson_id, student_id, auto_next)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Lesson {lesson_id} not found")
    return result


@router.post("/practice/{session_id}/stream-frame", response_model=PredictionResponse)
async def stream_frame(session_id: str, file: UploadFile = File(...)):
    """
    Ingests continuous webcam frames during a practice attempt,
    applies Hand Detection, caches metrics in rolling motion buffer,
    and returns immediate frame predictions.
    """
    try:
        image_bytes = await file.read()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read file: {e}")

    prediction = _gesture_service.predict(image_bytes)

    # Log to rolling buffer
    from app.services.motion_capture_service import get_motion_capture_manager
    motion_mgr = get_motion_capture_manager()
    motion_session = motion_mgr.get_or_create(session_id)
    motion_session.add_prediction(prediction)

    return prediction


@router.post("/practice/{session_id}/attempt", response_model=AttemptResponse)
def submit_attempt(session_id: str, payload: AttemptRequest):
    """Submits the final stabilized attempt for grading."""
    result = assessment_service.submit_attempt(
        session_id=session_id,
        student_id=payload.student_id,
        predicted_class=payload.predicted_class,
        correct=payload.is_correct,
        confidence=payload.confidence,
        inference_time_ms=payload.inference_time_ms
    )
    if result is None:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    return result


@router.post("/practice/{session_id}/end", response_model=EndPracticeResponse)
def end_practice(session_id: str):
    """Ends the practice session."""
    result = assessment_service.end_practice(session_id)
    if result is None:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found")
    return result