from sqlalchemy.orm import Session

from backend.app.models.user import User


class UserRepository:

    def get_by_email(
        self,
        db: Session,
        email: str
    ):

        return (
            db.query(User)
            .filter(User.email == email)
            .first()
        )

    def create_user(
        self,
        db: Session,
        user: User
    ):

        db.add(user)
        db.commit()
        db.refresh(user)

        return user