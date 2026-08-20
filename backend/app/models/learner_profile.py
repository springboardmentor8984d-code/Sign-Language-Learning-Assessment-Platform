from sqlalchemy import Column
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import ForeignKey

from backend.app.database.base import Base


class LearnerProfile(Base):

    __tablename__ = "learner_profiles"

    profile_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.user_id"),
        nullable=False
    )

    college = Column(
        String(100)
    )

    department = Column(
        String(100)
    )

    year = Column(
        Integer
    )

    avatar = Column(
        String(255)
    )

    bio = Column(
        String(255)
    )