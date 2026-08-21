"""
config.py
-----------
Sprint 1 / Phase 2: single source of truth for every configurable
value in the app. Everything here can be overridden with an
environment variable of the same name (see .env.example at the repo
root) - nothing here is a secret by itself, it's just the schema +
safe defaults for local/dev use.

Import ONE shared instance everywhere:

    from app.core.config import settings
    settings.CONFIDENCE_THRESHOLD

Do not read os.environ directly anywhere else in the app - if a new
tunable value is needed, add it here so it stays discoverable in one
place instead of scattered across files.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # --- App identity / environment ---
    APP_NAME: str = "Sign Language Learning & Assessment Platform"
    APP_ENV: str = "development"  # "development" | "production"
    DEBUG: bool = True
    API_PREFIX: str = ""

    # --- CORS ---
    # Comma-separated list of allowed origins, e.g. "http://localhost:5173,https://myapp.com"
    # Not required for the default deployment (frontend is served by FastAPI itself,
    # same-origin), but needed if the frontend is ever hosted separately.
    CORS_ORIGINS: str = ""

    # --- Public app URL (Sprint 8 / Phase 26) ---
    # Used to build the certificate-verification QR code URL
    # (PUBLIC_APP_URL + "/verify-certificate/{code}"). Deliberately
    # configurable rather than hardcoded "localhost" - production
    # deployment overrides this via the environment so printed/downloaded
    # certificate PDFs always point at a real, reachable URL.
    PUBLIC_APP_URL: str = "http://localhost:5173"

    # --- Database (Sprint 3) ---
    # Safe local-dev default - matches the `signpath_dev` database created by
    # docs/database_migration_guide.md's setup steps. Production MUST override
    # this via the environment; see get_database_url() below for the guard.
    DATABASE_URL: str = "postgresql+psycopg://signpath:signpath_dev_pw@localhost:5432/signpath_dev"
    DATABASE_ECHO: bool = False  # set True locally to log every SQL statement

    # --- Auth / security ---
    # No production default on purpose - see get_secret_key() below, which
    # refuses to silently fall back to the dev value when APP_ENV=production.
    SECRET_KEY: str = "dev-secret-change-me"
    # Sprint 4 (Phase 7): short-lived access token. TOKEN_EXPIRY_HOURS is kept
    # (deprecated) only so any external doc/script still referencing it
    # doesn't silently break; ACCESS_TOKEN_EXPIRE_MINUTES is authoritative.
    TOKEN_EXPIRY_HOURS: int = 24
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    # Sprint 4 (Phase 8): opaque refresh tokens, stored hashed in Postgres.
    REFRESH_TOKEN_EXPIRE_DAYS: int = 14

    # --- Login rate limiting (Phase 24) ---
    # In-memory, single-process limiter - correct for local/dev and a single
    # uvicorn worker, NOT correct across multiple workers/machines. See
    # app/services/rate_limiter.py and docs/authentication_architecture.md
    # §Rate Limiting for the documented production requirement (Redis).
    LOGIN_RATE_LIMIT_ATTEMPTS: int = 5
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = 300

    # --- Refresh token cookie (Phase 21) ---
    # The refresh token is set as an HttpOnly cookie (never touched by
    # frontend JS / never in localStorage). `Secure` is forced on
    # automatically whenever APP_ENV=production (see main.py), regardless
    # of this setting, so a misconfigured .env can't accidentally ship a
    # non-Secure cookie to production.
    REFRESH_TOKEN_COOKIE_NAME: str = "signpath_refresh_token"

    # --- AI / model ---
    MODEL_VERSION: str | None = None  # None = "use the highest-numbered model_v*.joblib automatically"
    CONFIDENCE_THRESHOLD: float = 0.60

    # --- Sign Accuracy Assessment Engine (Sprint 5) ---
    ASSESSMENT_DEBUG: bool = False  # Phase 29: exposes raw geometry/angles/thresholds - dev only, never for learners
    REFERENCE_PROFILE_VERSION: str | None = None  # None = auto-pick highest version, like MODEL_VERSION above

    # --- Real-time pipeline tuning ---
    TEMPORAL_BUFFER_SIZE: int = 25          # rolling landmark history per session (for a future sequence model)
    STABILITY_FRAME_COUNT: int = 5          # consecutive matching frames required to accept a prediction
    PERSON_VALIDATION_INTERVAL: int = 3     # run expensive person/pose checks every Nth frame (see docs/performance_baseline.md)
    AI_PROCESSING_WIDTH: int = 640          # frames are downscaled to this before MediaPipe processing
    AI_PROCESSING_HEIGHT: int = 480

    # --- Logging ---
    LOG_LEVEL: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()


def get_secret_key() -> str:
    """
    Returns the JWT signing key. In production this MUST come from the
    environment - if it's still the dev fallback while APP_ENV=production,
    that's a misconfiguration we want to fail loudly on, not silently
    accept (a hardcoded/well-known signing key in production means anyone
    can forge login tokens).
    """
    if settings.APP_ENV == "production" and settings.SECRET_KEY == "dev-secret-change-me":
        raise RuntimeError(
            "SECRET_KEY is still the development default while APP_ENV=production. "
            "Set a real SECRET_KEY environment variable before starting in production."
        )
    return settings.SECRET_KEY


_DEV_DATABASE_URL = "postgresql+psycopg://signpath:signpath_dev_pw@localhost:5432/signpath_dev"


def get_database_url() -> str:
    """
    Same principle as get_secret_key(): a production start with the
    hardcoded local-dev database URL almost certainly means DATABASE_URL
    wasn't actually set in the environment - fail loudly at startup
    rather than silently pointing production traffic at a database
    that (at best) doesn't exist, or (at worst) is someone's laptop.
    """
    if settings.APP_ENV == "production" and settings.DATABASE_URL == _DEV_DATABASE_URL:
        raise RuntimeError(
            "DATABASE_URL is still the development default while APP_ENV=production. "
            "Set a real DATABASE_URL environment variable before starting in production."
        )
    return settings.DATABASE_URL
