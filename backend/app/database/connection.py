from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# -----------------------------
# Database Configuration
# -----------------------------

DATABASE_URL = (
    "mysql+pymysql://root:Aravinthaa%40mysql@localhost/sign_language_db"
)

# -----------------------------
# SQLAlchemy Engine
# -----------------------------

engine = create_engine(
    DATABASE_URL,
    echo=True
)

# -----------------------------
# Database Session
# -----------------------------

SessionLocal = sessionmaker(
    autoflush=False,
    autocommit=False,
    bind=engine
)

# -----------------------------
# Dependency
# -----------------------------

def get_db():

    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()