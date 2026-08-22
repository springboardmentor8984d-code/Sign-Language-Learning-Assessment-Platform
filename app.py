from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
import time

# Database setup — importing `models` registers every table (User,
# LearnerProfile, AlphabetStat, AssessmentRecord) onto Base.metadata so
# create_all() below actually knows about them.
from database import Base, engine
import models  # noqa: F401 (imported for its side effect of registering tables)

# Import your modular routers
from routers.auth import router as auth_router
from routers.assessment import router as assessment_router
from routers.reports import router as reports_router
from routers.courses import router as courses_router
from routers.dashboard import router as dashboard_router
from routers.certification import router as certification_router

# Configure Enterprise Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[
        logging.FileHandler("server_logs.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Creates any missing tables on boot, and seeds starter content on a
    truly empty database. Safe to run every time — it never touches
    existing rows, so it won't wipe your data on restart."""
    Base.metadata.create_all(bind=engine)
    logger.info("Database ready (tables verified/created).")
    _seed_starter_content()
    yield
    # (nothing to clean up on shutdown yet)


def _seed_starter_content():
    from database import SessionLocal
    from models import User, UserRole, Course, Lesson, CourseCategory
    from auth_utils import hash_password

    db = SessionLocal()
    try:
        if db.query(Course).count() > 0:
            return  # already seeded (or an instructor created real courses) — never overwrite

        admin = db.query(User).filter(User.email == "admin@signtutor.dev").first()
        if not admin:
            admin = User(
                full_name="System Admin",
                email="admin@signtutor.dev",
                hashed_password=hash_password("ChangeMe123!"),
                role=UserRole.admin,
            )
            db.add(admin)
            db.flush()
            logger.info("Seeded default admin: admin@signtutor.dev / ChangeMe123! (change this password)")

        starter_courses = [
            ("Beginner Fingerspelling", CourseCategory.beginner_sign_language,
             [("Letters A-F", "A,B,C,D,E,F"), ("Letters G-M", "G,H,I,J,K,L,M")]),
            ("Intermediate Fingerspelling", CourseCategory.intermediate_sign_language,
             [("Letters N-S", "N,O,P,Q,R,S"), ("Letters T-Z", "T,U,V,W,X,Y,Z")]),
            ("Advanced Fingerspelling Challenge", CourseCategory.advanced_sign_language,
             [("Full Alphabet Review", "A,B,C,D,E,F,G,H,I,J,K,L,M,N,O,P,Q,R,S,T,U,V,W,X,Y,Z")]),
        ]
        for title, category, lessons in starter_courses:
            course = Course(title=title, description=f"{title} — auto-generated starter course.",
                             category=category, created_by=admin.id)
            db.add(course)
            db.flush()
            for i, (lesson_title, letters) in enumerate(lessons):
                db.add(Lesson(course_id=course.id, title=lesson_title, order_index=i, target_letters=letters))
        db.commit()
        logger.info("Seeded 3 starter courses (Beginner/Intermediate/Advanced).")
    finally:
        db.close()


app = FastAPI(title="Sign Language EdTech API", version="2.1", lifespan=lifespan)

# Allow cross-origin requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Attach Modular Routers
app.include_router(auth_router)
app.include_router(assessment_router)
app.include_router(reports_router)
app.include_router(courses_router)
app.include_router(dashboard_router)
app.include_router(certification_router)

# --- CENTRALIZED EXCEPTION HANDLING ---
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catches all unhandled server errors and prevents crashes."""
    logger.error(f"Internal Server Error: {request.method} {request.url} | Error: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"status": "error", "message": "An internal server error occurred.", "data": None}
    )

# --- REQUEST LOGGING MIDDLEWARE ---
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Logs every API request and its processing time."""
    start_time = time.time()
    logger.info(f"Incoming Request: {request.method} {request.url}")
    
    response = await call_next(request)
    
    process_time = round((time.time() - start_time) * 1000, 2)
    if response.status_code >= 400:
        logger.warning(f"Failed Request: {request.method} {request.url} | Status: {response.status_code}")
    else:
        logger.info(f"Successful Request: {request.method} {request.url} | Time: {process_time}ms")
        
    return response

@app.get("/")
def health_check():
    """Basic health check endpoint."""
    return {"status": "success", "message": "Production Backend is Online."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)