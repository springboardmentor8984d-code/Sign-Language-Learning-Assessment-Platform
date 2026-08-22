# routers/assessment.py
"""
Sign Accuracy Assessment Engine (spec Module 6) + AI Feedback (Module 7) +
Learning Progress Intelligence (Module 8), wired together — now authenticated
and persisted per-user in the database instead of one shared JSON file.
"""
from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from sqlalchemy.orm import Session
from typing import Optional
import cv2
import numpy as np
import time

from api_schemas import APIResponse
from database import get_db
from models import User, AssessmentRecord
from auth_utils import get_current_user
from services import profile_service, insight_service, feedback_service, course_service
from scripts.realtime_pipeline import RealTimePipeline

router = APIRouter(prefix="/api/v1/assessment", tags=["Assessment Workflow"])

# The trained model is a shared singleton (loaded once at startup) — it's
# stateless. Everything user-specific lives in the database, per request.
pipeline = RealTimePipeline(stabilization_frames=1)


@router.post("/submit", response_model=APIResponse)
async def submit_assessment(
    expected_gesture: str = Form(...),
    file: UploadFile = File(...),
    lesson_id: Optional[int] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    start_time = time.perf_counter()

    # 1. Image Decoding & Validation
    try:
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if frame is None:
            raise ValueError("Corrupted image file.")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid image format.")

    # 2. Input Validation Layer (Body/Hand Visibility via Holistic)
    state = pipeline.process_frame(frame)
    if not state["is_valid"]:
        return APIResponse(
            status="error",
            message="Input Validation Failed",
            data={"feedback": state["feedback"]},
        )

    # 3. Prediction & Scoring
    predicted = state["raw_prediction"]
    confidence = state["confidence"]
    is_correct = predicted == expected_gesture
    end_time = time.perf_counter()
    response_time_ms = round((end_time - start_time) * 1000, 2)

    feedback = state["feedback"]
    # Letter-specific hand-shape correction (currently real for A/B/V — see
    # services/feedback_service.py) — added before the generic summary line.
    feedback.extend(
        feedback_service.generate_structural_feedback(
            expected_gesture, predicted, state.get("raw_hand_landmarks")
        )
    )
    feedback.append(
        "Perfect execution!" if is_correct else f"AI detected '{predicted}', expected '{expected_gesture}'."
    )

    # 4. Store Assessment Record — one row per attempt, tagged to this user
    record = AssessmentRecord(
        user_id=current_user.id,
        expected_gesture=expected_gesture,
        predicted_gesture=predicted,
        is_correct=is_correct,
        confidence_score=confidence,
        response_time_ms=response_time_ms,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    # 5. Update Learner Profile & Generate Next Queue (this user only)
    profile_service.update_profile(db, current_user.id, expected_gesture, is_correct, confidence)
    insights = insight_service.generate_insights(db, current_user.id)
    next_queue = profile_service.generate_practice_queue(db, current_user.id, insights)
    profile = profile_service.get_or_create_profile(db, current_user.id)

    # 5b. If practicing inside a course lesson, scope the "what's next"
    # suggestion to that lesson's letters instead of the global queue.
    lesson_progress = None
    if lesson_id is not None:
        lesson = course_service.get_lesson(db, lesson_id)
        if lesson:
            next_letter = course_service.next_letter_in_lesson(db, current_user.id, lesson)
            lesson_progress = course_service.compute_lesson_progress(db, current_user.id, lesson)
            lesson_progress["next_letter"] = next_letter
            lesson_progress["lesson_complete"] = next_letter is None

    # 6. Unified JSON Response
    return APIResponse(
        status="success",
        message="Assessment processed successfully.",
        data={
            "assessment": {
                "timestamp": record.timestamp.isoformat(),
                "expected_gesture": record.expected_gesture,
                "predicted_gesture": record.predicted_gesture,
                "is_correct": record.is_correct,
                "confidence_score": record.confidence_score,
            },
            "feedback": feedback,
            "inference_time_ms": response_time_ms,
            "updated_dashboard": profile_service.profile_to_dict(profile),
            "next_recommendations": next_queue,
            "lesson_progress": lesson_progress,
        },
    )


@router.get("/dashboard", response_model=APIResponse)
def get_my_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Current user's profile + error-pattern insights. Lets the frontend show
    progress on page load, not just right after an attempt."""
    profile = profile_service.get_or_create_profile(db, current_user.id)
    insights = insight_service.generate_insights(db, current_user.id)
    return APIResponse(
        status="success",
        message="Dashboard data retrieved.",
        data={
            "profile": profile_service.profile_to_dict(profile),
            "insights": insights,
        },
    )
