from sqlalchemy.orm import Session

from backend.app.models.learner_profile import LearnerProfile


class LearnerRepository:

    def create(self, db: Session, profile: LearnerProfile):
        db.add(profile)
        db.commit()
        db.refresh(profile)
        return profile

    def get_by_user_id(self, db: Session, user_id: int):
        return (
            db.query(LearnerProfile)
            .filter(LearnerProfile.user_id == user_id)
            .first()
        )

    def update(self, db: Session, profile: LearnerProfile):
        db.commit()
        db.refresh(profile)
        return profile