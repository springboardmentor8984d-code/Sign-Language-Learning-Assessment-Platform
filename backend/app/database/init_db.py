from backend.app.database.connection import engine
from backend.app.database.base import Base

# Import all models to ensure they are registered with Base.metadata
import backend.app.models  # noqa


def create_database():
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    create_database()
    print("Database tables created successfully.")