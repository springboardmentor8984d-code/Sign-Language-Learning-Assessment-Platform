from datetime import datetime

from sqlalchemy import Column
from sqlalchemy import Integer
from sqlalchemy import Float
from sqlalchemy import Boolean
from sqlalchemy import String
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey

from backend.app.database.base import Base


class PracticeAttempt(Base):

    __tablename__ = "practice_attempts"

    attempt_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    session_id = Column(
        Integer,
        ForeignKey("practice_sessions.session_id"),
        nullable=False
    )

    expected_sign = Column(
        String(10),
        nullable=True
    )

    predicted_sign = Column(
        String(10),
        nullable=False
    )

    confidence = Column(
        Float,
        nullable=False
    )

    processing_time = Column(
        Float,
        nullable=False
    )

    is_correct = Column(
        Boolean,
        default=False
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )