from sqlalchemy import Column
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import Text

from backend.app.database.base import Base


class Lesson(Base):

    __tablename__ = "lessons"

    lesson_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    sign = Column(
        String(10),
        nullable=False
    )

    description = Column(
        Text,
        nullable=False
    )

    meaning = Column(
        Text,
        nullable=False
    )

    image_path = Column(
        String(255),
        nullable=False
    )

    difficulty = Column(
        String(20),
        nullable=False
    )