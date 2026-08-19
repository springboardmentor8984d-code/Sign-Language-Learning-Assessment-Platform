from sqlalchemy import Column
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import DateTime
from sqlalchemy import Enum

from datetime import datetime

from backend.app.database.base import Base


class User(Base):

    __tablename__ = "users"

    user_id = Column(
        Integer,
        primary_key=True,
        index=True,
        autoincrement=True
    )

    full_name = Column(
        String(100),
        nullable=False
    )

    email = Column(
        String(100),
        unique=True,
        nullable=False
    )

    password_hash = Column(
        String(255),
        nullable=False
    )

    role = Column(
        Enum(
            "LEARNER",
            "INSTRUCTOR",
            "ACCESSIBILITY_TRAINER",
            "ADMIN",
            name="user_roles"
        ),
        default="LEARNER",
        nullable=False
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )