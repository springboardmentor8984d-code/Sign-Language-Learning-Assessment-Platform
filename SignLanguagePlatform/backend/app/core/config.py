"""
Central application configuration.

Everything is read from environment variables (with sane local-dev
defaults) so the same codebase runs unchanged in dev / staging / prod --
only the environment differs. Copy `.env.example` to `.env` to override.
"""

from __future__ import annotations

import os
from pathlib import Path

# Load a local .env file if python-dotenv is available (optional convenience;
# never required in production where real env vars are injected by the host).
try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # pragma: no cover - dotenv is an optional convenience only
    pass

BACKEND_ROOT = Path(__file__).resolve().parent.parent.parent
AI_ARTIFACTS_DIR = BACKEND_ROOT / "app" / "ai_artifacts"


class Settings:
    """Simple environment-backed settings object (no external dependency required)."""

    # --- General ---
    APP_NAME: str = "AI-Powered Sign Language Learning & Assessment Platform"
    APP_VERSION: str = "2.0.0"
    ENV: str = os.getenv("ENV", "development")
    DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"

    # --- CORS ---
    FRONTEND_ORIGINS: list = [
        origin.strip()
        for origin in os.getenv(
            "FRONTEND_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000",
        ).split(",")
        if origin.strip()
    ]

    # --- Database ---
    # Defaults to a local SQLite file so the project runs out-of-the-box with
    # zero setup. Point DATABASE_URL at Postgres in staging/production, e.g.
    #   postgresql+psycopg2://user:password@localhost:5432/sign_language_db
    # No other application code needs to change -- SQLAlchemy abstracts the
    # dialect away.
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", f"sqlite:///{BACKEND_ROOT / 'sign_language.db'}"
    )

    # --- Auth / JWT ---
    JWT_SECRET_KEY: str = os.getenv(
        "JWT_SECRET_KEY", "dev-only-insecure-secret-change-me-in-production"
    )
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))

    # --- AI / Prediction Engine ---
    AI_ARTIFACTS_DIR: Path = Path(os.getenv("AI_ARTIFACTS_DIR", str(AI_ARTIFACTS_DIR)))
    MODEL_FILE: str = "best_model.pkl"
    SCALER_FILE: str = "scaler.pkl"
    LABEL_ENCODER_FILE: str = "label_encoder.pkl"
    FEATURE_COLUMNS_FILE: str = "feature_columns.pkl"
    MODEL_METADATA_FILE: str = "model_metadata.json"

    # Minimum landmark-detection confidence before we trust a prediction enough
    # to record it as a scored assessment attempt.
    MIN_PREDICTION_CONFIDENCE: float = float(os.getenv("MIN_PREDICTION_CONFIDENCE", "0.0"))

    # --- Reference images (Kaggle grassknoted/asl-alphabet) ---
    KAGGLE_DATASET_SLUG: str = "grassknoted/asl-alphabet"
    REFERENCE_IMAGES_DIR: Path = Path(
        os.getenv("REFERENCE_IMAGES_DIR", str(BACKEND_ROOT / "reference_images"))
    )

    # --- Reports ---
    REPORTS_OUTPUT_DIR: Path = Path(
        os.getenv("REPORTS_OUTPUT_DIR", str(BACKEND_ROOT / "generated_reports"))
    )

    # --- ASL reference-image generator (see services/course/) ---
    ASL_IMAGES_DIR: Path = Path(
        os.getenv("ASL_IMAGES_DIR", str(BACKEND_ROOT / "asl_reference_images"))
    )


settings = Settings()

# Ensure runtime directories exist.
settings.REPORTS_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
settings.REFERENCE_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
settings.ASL_IMAGES_DIR.mkdir(parents=True, exist_ok=True)
