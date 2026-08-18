from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.api import auth, courses, analytics
from app.routers import websocket
from app.db.session import engine, SessionLocal
from app.db.models import Base
from app.db.seed import seed_starter_courses
import app.models.course  # Ensure models are registered

from sqlalchemy import text, inspect
import logging

# Create DB tables
Base.metadata.create_all(bind=engine)

# Dynamic DB upgrades
logger = logging.getLogger("uvicorn.error")
try:
    inspector = inspect(engine)
    if "quiz_questions" in inspector.get_table_names():
        columns = [col['name'] for col in inspector.get_columns('quiz_questions')]
        if 'question_type' not in columns:
            logger.info("Database Upgrade: Column 'question_type' not found in 'quiz_questions'. Running ALTER TABLE...")
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE quiz_questions ADD COLUMN question_type VARCHAR(50) DEFAULT 'TEXT_MCQ'"))
            logger.info("Database Upgrade: Column 'question_type' added to 'quiz_questions' successfully.")
            
    if "users" in inspector.get_table_names():
        columns = [col['name'] for col in inspector.get_columns('users')]
        if 'role' not in columns:
            logger.info("Database Upgrade: Column 'role' not found in 'users'. Running ALTER TABLE...")
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE users ADD COLUMN role VARCHAR(50) DEFAULT 'Learner'"))
            logger.info("Database Upgrade: Column 'role' added to 'users' successfully.")
            
    if "courses" in inspector.get_table_names():
        columns = [col['name'] for col in inspector.get_columns('courses')]
        if 'created_by_id' not in columns:
            logger.info("Database Upgrade: Column 'created_by_id' not found in 'courses'. Running ALTER TABLE...")
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE courses ADD COLUMN created_by_id INTEGER REFERENCES users(id) ON DELETE SET NULL"))
            logger.info("Database Upgrade: Column 'created_by_id' added to 'courses' successfully.")
        if 'is_approved' not in columns:
            logger.info("Database Upgrade: Column 'is_approved' not found in 'courses'. Running ALTER TABLE...")
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE courses ADD COLUMN is_approved BOOLEAN DEFAULT 0"))
            logger.info("Database Upgrade: Column 'is_approved' added to 'courses' successfully.")
except Exception as e:
    logger.error(f"Database Upgrade: Error updating database schemas: {e}")

app = FastAPI(title=settings.PROJECT_NAME)

@app.on_event("startup")
def startup_event():
    db = SessionLocal()
    try:
        seed_starter_courses(db)
        from app.db.seed import seed_users, seed_demo_operational_data
        seed_users(db)
        seed_demo_operational_data(db)
    finally:
        db.close()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from app.api import auth, courses, analytics, quizzes, notifications
from app.routers import websocket, reports

app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["auth"])
app.include_router(courses.router, prefix=f"{settings.API_V1_STR}/courses", tags=["courses"])
app.include_router(analytics.router, prefix=f"{settings.API_V1_STR}/analytics", tags=["analytics"])
app.include_router(quizzes.router, prefix=f"{settings.API_V1_STR}/quizzes", tags=["quizzes"])
app.include_router(notifications.router, prefix=f"{settings.API_V1_STR}/notifications", tags=["notifications"])
app.include_router(reports.router)
app.include_router(websocket.router)





@app.get("/")
def read_root():
    return {"message": "Welcome to the Sign Language Platform API"}
