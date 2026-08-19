from sqlalchemy.orm import Session

from backend.app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)
from backend.app.models.user import User
from backend.app.repositories.user_repository import UserRepository
from backend.app.schemas.auth import UserRegister, UserLogin

VALID_ROLES = {"LEARNER", "INSTRUCTOR", "ACCESSIBILITY_TRAINER", "ADMIN"}


class AuthService:

    def __init__(self):
        self.user_repository = UserRepository()

    def register(
        self,
        db: Session,
        user_data: UserRegister
    ):
        # Public registration only allows LEARNER
        requested_role = (user_data.role or "LEARNER").upper()
        if requested_role not in VALID_ROLES:
            raise ValueError(f"Invalid role: {requested_role}")
        if requested_role != "LEARNER":
            raise ValueError(
                "Only Learner accounts can be created via public registration. "
                "Instructor, Accessibility Trainer, and Admin accounts must be "
                "created by an existing Administrator."
            )

        existing_user = self.user_repository.get_by_email(
            db,
            user_data.email
        )

        if existing_user:
            raise ValueError(
                "Email already registered."
            )

        new_user = User(
            full_name=user_data.full_name,
            email=user_data.email,
            password_hash=hash_password(
                user_data.password
            ),
            role="LEARNER"
        )

        return self.user_repository.create_user(
            db,
            new_user
        )

    def login(
        self,
        db: Session,
        login_data: UserLogin
    ):

        user = self.user_repository.get_by_email(
            db,
            login_data.email
        )

        if user is None:
            raise ValueError(
                "Invalid email or password."
            )

        if not verify_password(
            login_data.password,
            user.password_hash
        ):
            raise ValueError(
                "Invalid email or password."
            )

        # Validate selected_role matches actual role
        selected = (login_data.selected_role or "LEARNER").upper()
        if selected not in VALID_ROLES:
            raise ValueError(
                f"Invalid role selected: {selected}"
            )

        if user.role != selected:
            raise ValueError(
                "Selected role does not match this account."
            )

        token = create_access_token(
            {
                "sub": user.email,
                "role": user.role
            }
        )

        return {
            "access_token": token,
            "token_type": "bearer",
            "role": user.role
        }