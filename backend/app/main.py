from fastapi import FastAPI
import backend.app.models

from backend.app.api.health import router as health_router
from backend.app.api.predict import router as prediction_router
from backend.app.api.lesson import router as lesson_router
from backend.app.api.session import router as session_router
from backend.app.api.auth import router as auth_router
from backend.app.api.user import router as user_router
from backend.app.api.learner import router as learner_router
from backend.app.api.admin import router as admin_router
from backend.app.api.preprocess import router as preprocess_router
from backend.app.api.report_api import router as report_router

from backend.app.api.courses_api import router as courses_router
from backend.app.api.assessments_api import router as assessments_router
from backend.app.api.certificates_api import router as certificates_router
from backend.app.api.admin_extended_api import router as admin_extended_router
from backend.app.api.instructor_api import router as instructor_router
from backend.app.api.trainer_api import router as trainer_router
from backend.app.api.notifications_api import router as notifications_router

from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="Sign Language Recognition API",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(prediction_router)
app.include_router(lesson_router)
app.include_router(session_router)
app.include_router(auth_router)
app.include_router(user_router)
app.include_router(learner_router)
app.include_router(admin_router)
app.include_router(preprocess_router)
app.include_router(report_router)

# New Role-Based Learning Platform Routes
app.include_router(courses_router)
app.include_router(assessments_router)
app.include_router(certificates_router)
app.include_router(admin_extended_router)
app.include_router(instructor_router)
app.include_router(trainer_router)
app.include_router(notifications_router)