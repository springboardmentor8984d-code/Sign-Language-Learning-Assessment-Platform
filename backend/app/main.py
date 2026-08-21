import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.logging_config import configure_logging

configure_logging()
logger = logging.getLogger(__name__)

from app.api.health import router as health_router
from app.api.auth import router as auth_router
from app.api.profile import router as profile_router
from app.api.admin import router as admin_router
from app.api.staff import router as staff_router
from app.api.analytics import router as analytics_router
from app.api.analytics import recommendations_router
from app.api.predictions import router as predictions_router
from app.api.lessons import router as lessons_router
from app.api.courses import router as courses_router
from app.api.practice import router as practice_router
from app.api.preprocessing import router as preprocessing_router
from app.api.progress import router as progress_router
from app.api.reports import router as reports_router
from app.api.assessments import router as assessments_router
from app.api.certificates import router as certificates_router
from app.services.exceptions import NoHandDetectedError


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("%s starting up (env=%s, debug=%s)", settings.APP_NAME, settings.APP_ENV, settings.DEBUG)
    from app.ai.ml.inference.model_loader import load_latest_model
    model, version = load_latest_model()
    if model is not None:
        logger.info("AI engine initialized. Active model version: %s", version)
    else:
        logger.warning("AI engine initialized, but no trained model was found - predictions will be unavailable.")
    yield


app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG, lifespan=lifespan)

if settings.CORS_ORIGINS:
    origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(profile_router)
app.include_router(admin_router)
app.include_router(staff_router)
app.include_router(analytics_router)
app.include_router(recommendations_router)
app.include_router(predictions_router)
app.include_router(lessons_router)
app.include_router(courses_router)
app.include_router(practice_router)
app.include_router(preprocessing_router)
app.include_router(progress_router)
app.include_router(reports_router)
app.include_router(assessments_router)
app.include_router(certificates_router)


# --- Phase 7: standardized error responses ---
# Every error the frontend sees comes back as {"success": false, "error": {"code", "message"}},
# whether it's an AI-input problem, a validation error, or something unexpected. Stack traces
# are never sent to the client - only logged server-side.

def _error_response(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"success": False, "error": {"code": code, "message": message}})


@app.exception_handler(NoHandDetectedError)
async def no_hand_detected_handler(request: Request, exc: NoHandDetectedError):
    return _error_response(422, "NO_HAND_DETECTED", str(exc))


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return _error_response(422, "VALIDATION_ERROR", "The request was invalid. Check the submitted fields.")


@app.exception_handler(HTTPException)
async def http_exception_override(request: Request, exc: HTTPException):
    # Preserve existing frontend contract: api.js reads `detail` off 401/404/409/etc
    # responses raised via HTTPException(...) elsewhere in the app - only WRAP with the
    # standardized envelope, don't strip the field frontend code already depends on.
    code = {401: "UNAUTHORIZED", 403: "FORBIDDEN", 404: "NOT_FOUND", 409: "CONFLICT"}.get(exc.status_code, "HTTP_ERROR")
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "error": {"code": code, "message": str(exc.detail)}, "detail": exc.detail},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return _error_response(500, "INTERNAL_ERROR", "Something went wrong on our end. Please try again.")


# --- Health / readiness ---

@app.get("/ready")
def readiness():
    """
    Phase 9 (Sprint 1) + Phase 19 (Sprint 3): cheap readiness check -
    does NOT run inference and does NOT run an expensive database
    query, just confirms the model is loaded in memory and the
    database is reachable (`SELECT 1`, not a real table query).
    """
    from app.ai.ml.inference.model_loader import load_latest_model
    from app.database.session import check_database_connection

    model, version = load_latest_model()
    db_connected = check_database_connection()
    overall_ready = model is not None and db_connected
    return {
        "status": "ready" if overall_ready else "degraded",
        "model_loaded": model is not None,
        "model_version": version,
        "database": "connected" if db_connected else "unreachable",
    }


# --- Static file serving (built frontend + generated reports) ---
_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_FRONTEND_DIST = _PROJECT_ROOT / "frontend" / "dist"
_REPORTS_DIR = _PROJECT_ROOT / "reports"

if _REPORTS_DIR.is_dir():
    app.mount("/report-files", StaticFiles(directory=_REPORTS_DIR), name="report-files")

# Sprint 8 / Phase 27, 32: `StaticFiles(html=True)` below serves
# index.html for `/` and for real directories, but NOT for an
# arbitrary unknown path like `/verify-certificate/{code}` - a fresh
# (non-SPA-navigated) browser load of a certificate's QR-code URL
# would otherwise 404 in production. This is the one deep-linkable
# frontend route the app has (see frontend/src/App.jsx's
# matchVerifyCertificateRoute), so it gets a narrowly-scoped
# SPA-fallback registered before the catch-all static mount - not a
# blanket fallback for every unknown path, which would risk masking
# genuine 404s elsewhere.
if _FRONTEND_DIST.is_dir():
    _INDEX_HTML = _FRONTEND_DIST / "index.html"

    @app.get("/verify-certificate/{verification_code}", include_in_schema=False)
    def serve_verify_certificate_page(verification_code: str):
        from fastapi.responses import FileResponse

        return FileResponse(_INDEX_HTML)

    # Mounted last / at root so it doesn't shadow the API routes above.
    # Run `npm run build` inside frontend/ to (re)generate this folder.
    app.mount("/", StaticFiles(directory=_FRONTEND_DIST, html=True), name="frontend")
