"""
FastAPI application entrypoint for the AI-Powered Sign Language Learning &
Assessment Platform.

Run locally with:
    uvicorn app.main:app --reload --port 8000

Then open http://localhost:8000/docs for the interactive Swagger UI.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import (
    admin,
    analytics,
    assessment,
    assessments,
    auth,
    certificates,
    course,
    feedback,
    instructor,
    predict,
    realtime,
    reports,
    trainer,
)
from app.core.config import settings
from app.core.logging_config import configure_logging, get_logger
from app.database.session import init_db

configure_logging()
logger = get_logger("asl_pipeline.main")

app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Backend API powering real-time gesture prediction (Random Forest + "
        "MediaPipe), assessment scoring, rule-based feedback, learning "
        "analytics, and progress reports for the Sign Language Learning "
        "platform. Architecture is modular so the classifier can later be "
        "swapped for an LSTM/Transformer trained on WLASL for word-level "
        "recognition without changing the API surface."
    ),
    version=settings.APP_VERSION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.FRONTEND_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def on_startup() -> None:
    logger.info("Starting %s v%s (env=%s)", settings.APP_NAME, settings.APP_VERSION, settings.ENV)
    init_db()
    logger.info("Database tables ensured at %s", settings.DATABASE_URL)


app.include_router(auth.router)
app.include_router(predict.router)
app.include_router(assessment.router)
app.include_router(feedback.router)
app.include_router(analytics.router)
app.include_router(reports.router)
app.include_router(course.router)
app.include_router(realtime.router)
app.include_router(assessments.router)
app.include_router(certificates.router)
app.include_router(admin.router)
app.include_router(instructor.router)
app.include_router(trainer.router)


@app.get("/", tags=["Health"])
async def root() -> dict:
    return {
        "status": "ok",
        "service": "sign-language-platform-backend",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health() -> dict:
    from app.api.v1.predict import prediction_engine

    return {
        "status": "healthy",
        "model_name": prediction_engine.model_name,
        "num_classes": len(prediction_engine.class_names),
        "feature_count": len(prediction_engine.feature_columns),
        "database_url": settings.DATABASE_URL,
    }
