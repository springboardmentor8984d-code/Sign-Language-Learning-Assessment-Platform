from datetime import datetime

from sqlalchemy import Column
from sqlalchemy import Integer
from sqlalchemy import DateTime
from sqlalchemy import Enum
from sqlalchemy import ForeignKey

from backend.app.database.base import Base


class PracticeSession(Base):

    __tablename__ = "practice_sessions"

    session_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.user_id"),
        nullable=False
    )

    lesson_id = Column(
        Integer,
        ForeignKey("lessons.lesson_id"),
        nullable=True
    )

    start_time = Column(
        DateTime,
        default=datetime.utcnow
    )

    end_time = Column(
        DateTime,
        nullable=True
    )

    attempts = Column(
        Integer,
        default=0
    )

    status = Column(
        Enum(
            "ACTIVE",
            "COMPLETED",
            name="session_status"
        ),
        default="ACTIVE"
    )