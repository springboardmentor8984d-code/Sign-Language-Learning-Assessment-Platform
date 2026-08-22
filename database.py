"""
Database engine + session management.

WHY THIS FILE EXISTS:
The original project stored everything in flat files — assessment_history.json,
learner_profile.json, student_progress.csv — with no user_id anywhere. That
meant every learner shared the exact same profile and history. This file sets
up a real database so every user gets their own rows.

Defaults to SQLite (zero setup — a single file, works immediately). Point
DATABASE_URL at Postgres in your .env when you're ready to deploy; nothing
else in the codebase has to change because we only ever talk to the database
through SQLAlchemy.
"""
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./sign_language_platform.db")

# SQLite needs this flag when used from a threaded server like FastAPI/uvicorn.
# Postgres/MySQL don't need it and ignore the extra arg cleanly if you switch.
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """FastAPI dependency: yields a DB session per-request and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
