"""
backend/app/main.py

FastAPI server exposing REAL ASL model inference.

The model loads ONCE at server startup (via the /api/predict/asl endpoint's
first call, memoized by lru_cache) - it is never retrained per-request.

Run from the backend/ directory:
    uvicorn app.main:app --reload --port 8000
"""

import json
from pathlib import Path
from datetime import datetime, timezone

from fastapi import FastAPI, UploadFile, File, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.ml.inference import predict_asl_image
from app.ml.asl_model import get_asl_model
from app.ml.wlasl_inference import predict_wlasl_video
from app.ml.wlasl_model import get_wlasl_model

from app.db import Base, engine, get_db
from app.models import User, PracticeAttempt, Certificate
from app.schemas import (
    RegisterRequest, LoginRequest, TokenResponse, UserResponse,
    LogAttemptRequest, CourseProgress, CertificateResponse, AdminUserSummary,
)
from app.auth import (
    hash_password, verify_password, create_access_token,
    get_current_user, get_current_admin,
)
from app.courses import COURSES, get_course_items
from app.certificates import generate_certificate_pdf

# ---- PATHS -----------------------------------------------------------
PROJECT_ROOT = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform2")
PUBLIC_DIR = PROJECT_ROOT / "public"
SIGNS_METADATA_PATH = PROJECT_ROOT / "metadata" / "signs.json"
# ------------------------------------------------------------------------

app = FastAPI(title="Sign Language Platform API")

# Allow the frontend dev server to call this API. Tighten origins in production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve public/signs/asl/<CLASS>/reference.jpg as real static files, e.g.
# GET http://localhost:8000/public/signs/asl/A/reference.jpg
if PUBLIC_DIR.exists():
    app.mount("/public", StaticFiles(directory=str(PUBLIC_DIR)), name="public")


@app.on_event("startup")
def load_models_on_startup():
    # Create real DB tables if they don't exist yet (safe to call every startup).
    Base.metadata.create_all(bind=engine)
    # Force both ML models to load once, right when the server starts,
    # instead of lazily on the first prediction request.
    get_asl_model()
    get_wlasl_model()
    print("[startup] Database ready. Models loaded and ready.")


@app.get("/")
def root():
    return {"status": "ok", "message": "Sign Language Platform API is running."}


@app.get("/api/health")
def health():
    asl = get_asl_model()
    wlasl = get_wlasl_model()
    return {
        "status": "ok",
        "asl_model_loaded": True,
        "asl_num_classes": len(asl.class_names),
        "asl_classes": asl.class_names,
        "wlasl_model_loaded": True,
        "wlasl_num_classes": len(wlasl.class_names),
        "wlasl_deployable_classes": sorted(wlasl.deployable_classes),
        "device": str(asl.device),
    }


@app.get("/api/signs")
def get_signs():
    """
    Returns the REAL signs metadata (generated in Phase 3 from actual
    dataset images) - the Learn UI fetches this to know what classes
    exist and where their reference images live.
    """
    if not SIGNS_METADATA_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail=f"signs.json not found at {SIGNS_METADATA_PATH}. "
                    f"Run preprocessing\\generate_reference_images.py first."
        )
    with open(SIGNS_METADATA_PATH, "r", encoding="utf-8") as f:
        signs = json.load(f)
    return signs


@app.post("/api/predict/asl")
async def predict_asl(file: UploadFile = File(...)):
    """
    Accepts an image file (a webcam frame or uploaded image) and returns
    a REAL prediction from the trained ASL model.
    """
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail=f"Expected an image file, got {file.content_type}")

    image_bytes = await file.read()
    if not image_bytes:
        raise HTTPException(status_code=400, detail="Empty file uploaded")

    try:
        result = predict_asl_image(image_bytes, top_k=5)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return result


@app.post("/api/predict/wlasl")
async def predict_wlasl(file: UploadFile = File(...)):
    """
    Accepts a short video (webcam recording of a word sign) and returns
    a REAL prediction from the trained WLASL LSTM. Runs the exact same
    landmark-extraction + normalization pipeline used to build the
    training data, on the uploaded clip.

    is_deployable_class tells the frontend whether this prediction lands
    on one of the 14 classes that actually tested SOLID - the Practice
    UI should only let users select/practice deployable glosses, since
    the other 6 can be confidently wrong.
    """
    video_bytes = await file.read()
    if not video_bytes:
        raise HTTPException(status_code=400, detail="Empty file uploaded")

    try:
        result = predict_wlasl_video(video_bytes, top_k=3)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return result


# =====================================================================
# AUTH
# =====================================================================

@app.post("/api/auth/register", response_model=UserResponse)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.username == payload.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already taken")
    if len(payload.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters")

    # First registered user becomes admin automatically (bootstrap - no
    # admins exist yet on a fresh database). Everyone after that is a
    # regular user unless promoted directly in the database.
    is_first_user = db.query(User).count() == 0
    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        role="admin" if is_first_user else "user",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@app.post("/api/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    token = create_access_token({"sub": user.username})
    return TokenResponse(access_token=token)


@app.get("/api/auth/me", response_model=UserResponse)
def get_me(user: User = Depends(get_current_user)):
    return user


# =====================================================================
# PRACTICE LOGGING + PROGRESS  (real attempts, tied to the logged-in user)
# =====================================================================

@app.post("/api/practice/log")
def log_practice_attempt(
    payload: LogAttemptRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.course not in COURSES:
        raise HTTPException(status_code=400, detail=f"Unknown course '{payload.course}'")

    attempt = PracticeAttempt(
        user_id=user.id,
        course=payload.course,
        item=payload.item,
        predicted=payload.predicted,
        correct=payload.correct,
        confidence=payload.confidence,
    )
    db.add(attempt)
    db.commit()
    return {"status": "logged", "attempt_id": attempt.id}


def _compute_progress(db: Session, user_id: int, course_key: str) -> CourseProgress:
    items = get_course_items(course_key)
    attempts = db.query(PracticeAttempt).filter(
        PracticeAttempt.user_id == user_id, PracticeAttempt.course == course_key
    ).all()

    correct_items = sorted({a.item for a in attempts if a.correct and a.item in items})
    remaining = sorted([i for i in items if i not in correct_items])
    percent = round(100 * len(correct_items) / len(items), 1) if items else 0.0

    return CourseProgress(
        course=course_key,
        total_items=len(items),
        items_correct=correct_items,
        items_remaining=remaining,
        percent_complete=percent,
        is_complete=(len(items) > 0 and len(remaining) == 0),
        total_attempts=len(attempts),
    )


@app.get("/api/progress/me")
def get_my_progress(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {course_key: _compute_progress(db, user.id, course_key) for course_key in COURSES}


# =====================================================================
# CERTIFICATES
# =====================================================================

@app.post("/api/certificates/claim", response_model=CertificateResponse)
def claim_certificate(
    course: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if course not in COURSES:
        raise HTTPException(status_code=400, detail=f"Unknown course '{course}'")

    progress = _compute_progress(db, user.id, course)
    if not progress.is_complete:
        raise HTTPException(
            status_code=400,
            detail=f"Course not complete yet ({len(progress.items_correct)}/{progress.total_items} items correct)."
        )

    existing = db.query(Certificate).filter(
        Certificate.user_id == user.id, Certificate.course == course
    ).first()
    if existing:
        return CertificateResponse(
            certificate_uid=existing.certificate_uid,
            course=existing.course,
            issued_at=existing.issued_at,
            download_url=f"/api/certificates/download/{existing.certificate_uid}",
        )

    cert = Certificate(user_id=user.id, course=course, pdf_path="")
    db.add(cert)
    db.commit()
    db.refresh(cert)

    pdf_path = generate_certificate_pdf(user.username, course, cert.certificate_uid, cert.issued_at)
    cert.pdf_path = str(pdf_path)
    db.commit()

    return CertificateResponse(
        certificate_uid=cert.certificate_uid,
        course=cert.course,
        issued_at=cert.issued_at,
        download_url=f"/api/certificates/download/{cert.certificate_uid}",
    )


@app.get("/api/certificates/me")
def get_my_certificates(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    certs = db.query(Certificate).filter(Certificate.user_id == user.id).all()
    return [
        CertificateResponse(
            certificate_uid=c.certificate_uid,
            course=c.course,
            issued_at=c.issued_at,
            download_url=f"/api/certificates/download/{c.certificate_uid}",
        )
        for c in certs
    ]


@app.get("/api/certificates/download/{certificate_uid}")
def download_certificate(certificate_uid: str, db: Session = Depends(get_db)):
    cert = db.query(Certificate).filter(Certificate.certificate_uid == certificate_uid).first()
    if not cert or not Path(cert.pdf_path).exists():
        raise HTTPException(status_code=404, detail="Certificate not found")
    return FileResponse(cert.pdf_path, media_type="application/pdf", filename=f"certificate-{certificate_uid}.pdf")


# =====================================================================
# ADMIN  (real enrollment/progress data across all users, admin-only)
# =====================================================================

@app.get("/api/admin/users", response_model=list[AdminUserSummary])
def admin_list_users(admin: User = Depends(get_current_admin), db: Session = Depends(get_db)):
    users = db.query(User).all()
    summaries = []
    for u in users:
        total_attempts = db.query(PracticeAttempt).filter(PracticeAttempt.user_id == u.id).count()
        asl_progress = _compute_progress(db, u.id, "asl_alphabet")
        wlasl_progress = _compute_progress(db, u.id, "wlasl_words")
        cert_count = db.query(Certificate).filter(Certificate.user_id == u.id).count()
        summaries.append(AdminUserSummary(
            id=u.id, username=u.username, role=u.role, created_at=u.created_at,
            total_attempts=total_attempts,
            asl_percent_complete=asl_progress.percent_complete,
            wlasl_percent_complete=wlasl_progress.percent_complete,
            certificates_earned=cert_count,
        ))
    return summaries


@app.get("/api/admin/stats")
def admin_stats(admin: User = Depends(get_current_admin), db: Session = Depends(get_db)):
    total_users = db.query(User).count()
    total_attempts = db.query(PracticeAttempt).count()
    correct_attempts = db.query(PracticeAttempt).filter(PracticeAttempt.correct == True).count()  # noqa: E712
    total_certificates = db.query(Certificate).count()

    return {
        "total_users": total_users,
        "total_practice_attempts": total_attempts,
        "overall_accuracy_percent": round(100 * correct_attempts / total_attempts, 1) if total_attempts else 0.0,
        "total_certificates_issued": total_certificates,
        "courses": {key: {"name": val["name"], "total_items": len(get_course_items(key))} for key, val in COURSES.items()},
    }
