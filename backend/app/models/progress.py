from sqlalchemy import Column
from sqlalchemy import Integer
from sqlalchemy import Float
from sqlalchemy import Boolean
from sqlalchemy import DateTime
from sqlalchemy import ForeignKey

from backend.app.database.base import Base


class Progress(Base):

    __tablename__ = "progress"

    progress_id = Column(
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
        nullable=False
    )

    completed = Column(
        Boolean,
        default=False
    )

    accuracy = Column(
        Float,
        default=0.0
    )

    last_practiced = Column(
        DateTime,
        nullable=True
    )