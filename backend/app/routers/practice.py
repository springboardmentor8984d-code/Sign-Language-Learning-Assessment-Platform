from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.models.course import Sign
from app.models.practice import PracticeSession, PracticeAttempt
from app.schemas.schemas import GestureFrameInput, PracticeAttemptCreate, AssessmentResultOut
from app.ai.assessment_engine import SignAssessmentEngine

router = APIRouter(prefix="/practice", tags=["Practice & Recognition"])

@router.post("/evaluate-frame", response_model=AssessmentResultOut)
def evaluate_frame(frame_in: GestureFrameInput, db: Session = Depends(get_db)):
    sign = db.query(Sign).filter(Sign.id == frame_in.sign_id).first()
    sign_name = sign.name if sign else "A"
    
    landmarks_dicts = [{"x": pt.x, "y": pt.y, "z": pt.z} for pt in frame_in.landmarks]
    metrics, feedback = SignAssessmentEngine.evaluate(
        sign_name=sign_name,
        captured_landmarks=landmarks_dicts,
        reference_landmarks=sign.reference_landmarks if sign else None,
        duration_seconds=2.0
    )
    
    passed = metrics["overall_sign_accuracy"] >= 70.0
    return AssessmentResultOut(
        sign_id=frame_in.sign_id,
        sign_name=sign_name,
        metrics=metrics,
        feedback=feedback,
        passed=passed
    )

@router.post("/attempt", response_model=AssessmentResultOut)
def record_attempt(attempt_in: PracticeAttemptCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sign = db.query(Sign).filter(Sign.id == attempt_in.sign_id).first()
    if not sign:
        raise HTTPException(status_code=404, detail="Sign not found")
    
    metrics, feedback = SignAssessmentEngine.evaluate(
        sign_name=sign.name,
        captured_landmarks=attempt_in.captured_landmarks or [],
        reference_landmarks=sign.reference_landmarks,
        duration_seconds=attempt_in.duration_seconds or 2.0
    )
    
    # Save attempt
    error_types = [fb["type"] for fb in feedback if fb.get("type") != "PERFECT_EXECUTION"]
    attempt = PracticeAttempt(
        session_id=attempt_in.session_id,
        user_id=current_user.id,
        sign_id=sign.id,
        hand_shape_score=metrics["hand_shape_accuracy"],
        motion_score=metrics["motion_accuracy"],
        timing_score=metrics["gesture_timing"],
        position_score=metrics["position_accuracy"],
        overall_score=metrics["overall_sign_accuracy"],
        feedback_text="; ".join([f["message"] for f in feedback]),
        error_types=error_types,
        captured_landmarks=attempt_in.captured_landmarks
    )
    db.add(attempt)
    db.commit()

    passed = metrics["overall_sign_accuracy"] >= 70.0
    return AssessmentResultOut(
        sign_id=sign.id,
        sign_name=sign.name,
        metrics=metrics,
        feedback=feedback,
        passed=passed
    )
