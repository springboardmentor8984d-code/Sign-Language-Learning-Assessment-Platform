from sqlalchemy.orm import Session

from backend.app.models.learner_profile import LearnerProfile
from backend.app.repositories.learner_repository import LearnerRepository
from backend.app.schemas.learner import (
    LearnerProfileCreate,
    LearnerProfileUpdate
)


class LearnerService:

    def __init__(self):
        self.repository = LearnerRepository()

    def create_profile(
        self,
        db: Session,
        user_id: int,
        profile_data: LearnerProfileCreate
    ):

        existing = self.repository.get_by_user_id(
            db,
            user_id
        )

        if existing:
            raise ValueError(
                "Profile already exists."
            )

        profile = LearnerProfile(
            user_id=user_id,
            college=profile_data.college,
            department=profile_data.department,
            year=profile_data.year,
            avatar=profile_data.avatar,
            bio=profile_data.bio
        )

        return self.repository.create(
            db,
            profile
        )

    def get_profile(
        self,
        db: Session,
        user_id: int
    ):

        profile = self.repository.get_by_user_id(
            db,
            user_id
        )

        if profile is None:
            raise ValueError(
                "Profile not found."
            )

        return profile

    def update_profile(
        self,
        db: Session,
        user_id: int,
        profile_data: LearnerProfileUpdate
    ):

        profile = self.repository.get_by_user_id(
            db,
            user_id
        )

        if profile is None:
            raise ValueError(
                "Profile not found."
            )

        data = profile_data.model_dump(exclude_unset=True)

        for key, value in data.items():
            setattr(profile, key, value)

        return self.repository.update(
            db,
            profile
        )