import os
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.app.database.session import get_db
from backend.app.core.dependencies import get_current_user
from backend.app.models.user import User
from backend.app.models.practice_session import PracticeSession as DbPracticeSession
from backend.app.models.practice_attempt import PracticeAttempt as DbPracticeAttempt
from backend.app.services.session_service import SessionService
from backend.app.schemas.session import PracticeSession as PracticeSessionSchema
from backend.app.schemas.attempt import (
    AttemptSubmissionRequest,
    AttemptSubmissionResponse,
)
from backend.app.ai.learning.assessment_engine import AssessmentEngine
from backend.app.ai.learning.attempt_record import AttemptRecord
from backend.app.ai.learning.attempt_storage import AttemptStorage
from backend.app.ai.learning.feedback_engine import FeedbackEngine
from backend.app.ai.learning.recommendation_engine import RecommendationEngine
from backend.app.ai.learning.confusion_analysis import ConfusionAnalysis

router = APIRouter(
    prefix="/sessions",
    tags=["Sessions"]
)

session_service = SessionService()

file_path = os.path.join(
    os.path.dirname(__file__),
    "..",
    "ai",
    "data",
    "practice_attempts.json"
)

attempt_storage = AttemptStorage(file_path)
assessment_engine = AssessmentEngine()
feedback_engine = FeedbackEngine()
recommendation_engine = RecommendationEngine()
confusion_analysis = ConfusionAnalysis(file_path)
processed_request_ids = set()


@router.post(
    "/attempt",
    response_model=AttemptSubmissionResponse
)
def submit_attempt(
    data: AttemptSubmissionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    student_name = current_user.full_name
    data.student = student_name

    # Idempotency check to prevent duplicate submissions
    if data.request_id and data.request_id in processed_request_ids:
        attempts = attempt_storage.load_attempts()
        for att in reversed(attempts):
            if (
                att.get("expected_gesture") == data.expected_gesture.upper()
                and att.get("student") == student_name
            ):
                return AttemptSubmissionResponse(
                    status="ASSESSED",
                    **att
                )

    class PredictionResultStub:
        def __init__(self, gesture, confidence, model_version, inference_time_ms):
            self.gesture = gesture
            self.confidence = confidence
            self.model_version = model_version
            self.inference_time_ms = inference_time_ms

    prediction_result = PredictionResultStub(
        gesture=data.predicted_gesture,
        confidence=data.confidence,
        model_version=data.model_version,
        inference_time_ms=data.inference_time_ms
    )

    # 1. Assessment
    assessment = assessment_engine.evaluate(
        expected_gesture=data.expected_gesture,
        prediction_result=prediction_result,
        gesture_stability=data.gesture_stability or 1.0,
        unstable_frames=data.unstable_frames or 0
    )

    # 2. Rule-Based Feedback Generation
    feedback = feedback_engine.generate_feedback(
        validation_status=data.validation_status or "VALID",
        confidence=assessment["confidence"],
        is_correct=assessment["correct"],
        gesture_stability=assessment["gesture_stability"],
        unstable_frames=data.unstable_frames or 0,
        time_to_complete_ms=assessment["inference_time_ms"],
        expected_gesture=assessment["expected_gesture"],
        predicted_gesture=assessment["predicted_gesture"]
    )

    # 3. Recalculate Recommendations
    all_attempts = attempt_storage.load_attempts()
    matrix = confusion_analysis.get_confusion_matrix(student_name)
    recs = recommendation_engine.generate_recommendations(
        attempts=all_attempts,
        confusion_matrix=matrix,
        limit=5
    )

    # 4. DB Persistence: Active PracticeSession
    db_session = None
    if data.session_id:
        db_session = db.query(DbPracticeSession).filter(
            DbPracticeSession.session_id == data.session_id,
            DbPracticeSession.user_id == current_user.user_id
        ).first()

    if not db_session:
        db_session = db.query(DbPracticeSession).filter(
            DbPracticeSession.user_id == current_user.user_id,
            DbPracticeSession.status == "ACTIVE"
        ).order_by(DbPracticeSession.session_id.desc()).first()

    if not db_session:
        db_session = DbPracticeSession(
            user_id=current_user.user_id,
            lesson_id=None,
            start_time=datetime.utcnow(),
            status="ACTIVE",
            attempts=0
        )
        db.add(db_session)
        db.commit()
        db.refresh(db_session)

    # 5. DB Persistence: Save Attempt into MySQL
    db_attempt = DbPracticeAttempt(
        session_id=db_session.session_id,
        expected_sign=assessment["expected_gesture"],
        predicted_sign=assessment["predicted_gesture"],
        confidence=assessment["confidence"],
        processing_time=assessment["inference_time_ms"],
        is_correct=assessment["correct"],
        created_at=datetime.utcnow()
    )
    db.add(db_attempt)
    db_session.attempts = (db_session.attempts or 0) + 1
    db.commit()

    # 6. JSON Sidecar Attempt Record Creation (for backwards compatibility with AI engines)
    record = AttemptRecord(
        student=student_name,
        expected_gesture=assessment["expected_gesture"],
        predicted_gesture=assessment["predicted_gesture"],
        correct=assessment["correct"],
        confidence=assessment["confidence"],
        inference_time_ms=assessment["inference_time_ms"],
        model_version=assessment["model_version"],
        session_id=db_session.session_id,
        gesture_stability=assessment["gesture_stability"],
        overall_score=assessment["overall_score"],
        feedback=feedback,
        next_recommended_alphabet=recs.get("next_recommended_alphabet")
    )

    attempt_storage.save_attempt(record)

    if data.request_id:
        processed_request_ids.add(data.request_id)

    response_data = record.to_dict()
    response_data["recommendations"] = recs.get("recommendations", [])

    return AttemptSubmissionResponse(
        status="ASSESSED",
        **response_data
    )


@router.post(
    "/start/{lesson_id}",
    response_model=PracticeSessionSchema
)
def start_session(
    lesson_id: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    lid = lesson_id if lesson_id > 0 else None
    new_session = DbPracticeSession(
        user_id=current_user.user_id,
        lesson_id=lid,
        start_time=datetime.utcnow(),
        status="ACTIVE",
        attempts=0
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    return PracticeSessionSchema(
        session_id=new_session.session_id,
        lesson_id=lesson_id,
        start_time=new_session.start_time.isoformat(),
        end_time=None,
        attempts=0
    )


@router.put(
    "/attempt/{session_id}",
    response_model=PracticeSessionSchema
)
def add_attempt(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = db.query(DbPracticeSession).filter(
        DbPracticeSession.session_id == session_id,
        DbPracticeSession.user_id == current_user.user_id
    ).first()
    if session is None:
        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )
    session.attempts = (session.attempts or 0) + 1
    db.commit()
    db.refresh(session)
    return PracticeSessionSchema(
        session_id=session.session_id,
        lesson_id=session.lesson_id or 0,
        start_time=session.start_time.isoformat() if session.start_time else "",
        end_time=session.end_time.isoformat() if session.end_time else "",
        attempts=session.attempts or 0
    )


@router.put(
    "/end/{session_id}",
    response_model=PracticeSessionSchema
)
def end_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = db.query(DbPracticeSession).filter(
        DbPracticeSession.session_id == session_id,
        DbPracticeSession.user_id == current_user.user_id
    ).first()
    if session is None:
        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )
    session.end_time = datetime.utcnow()
    session.status = "COMPLETED"
    db.commit()
    db.refresh(session)

    return PracticeSessionSchema(
        session_id=session.session_id,
        lesson_id=session.lesson_id or 0,
        start_time=session.start_time.isoformat() if session.start_time else "",
        end_time=session.end_time.isoformat() if session.end_time else "",
        attempts=session.attempts or 0
    )


@router.get(
    "",
    response_model=list[PracticeSessionSchema]
)
def get_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    sessions = db.query(DbPracticeSession).filter(
        DbPracticeSession.user_id == current_user.user_id
    ).all()
    return [
        PracticeSessionSchema(
            session_id=s.session_id,
            lesson_id=s.lesson_id or 0,
            start_time=s.start_time.isoformat() if s.start_time else "",
            end_time=s.end_time.isoformat() if s.end_time else "",
            attempts=s.attempts or 0
        ) for s in sessions
    ]


@router.get(
    "/{session_id}",
    response_model=PracticeSessionSchema
)
def get_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session = db.query(DbPracticeSession).filter(
        DbPracticeSession.session_id == session_id,
        DbPracticeSession.user_id == current_user.user_id
    ).first()
    if session is None:
        raise HTTPException(
            status_code=404,
            detail="Session not found"
        )
    return PracticeSessionSchema(
        session_id=session.session_id,
        lesson_id=session.lesson_id or 0,
        start_time=session.start_time.isoformat() if session.start_time else "",
        end_time=session.end_time.isoformat() if session.end_time else "",
        attempts=session.attempts or 0
    )