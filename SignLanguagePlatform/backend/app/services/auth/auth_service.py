"""AuthService -- user registration and credential verification."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import ALL_ROLES, ROLE_ADMIN, ROLE_LEARNER, User


class EmailAlreadyRegisteredError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class InvalidRoleError(Exception):
    pass


class AuthService:
    def register(self, db: Session, full_name: str, email: str, password: str, role: str = ROLE_LEARNER) -> User:
        """Self-registration for any of the four platform roles (learner,
        instructor, accessibility_trainer, admin) -- simple by design, no
        secret-key gate. `role` is validated against the known role set;
        an unrecognized value raises `InvalidRoleError` rather than
        silently defaulting, so a typo in a client never quietly creates
        the wrong kind of account."""
        if role not in ALL_ROLES:
            raise InvalidRoleError(f"Unknown role: {role}")
        return self._create_user(db, full_name, email, password, role=role)

    def register_admin(self, db: Session, full_name: str, email: str, password: str) -> User:
        """Convenience wrapper for the dedicated /admin/register route --
        identical to register(..., role='admin')."""
        return self._create_user(db, full_name, email, password, role=ROLE_ADMIN)

    def _create_user(self, db: Session, full_name: str, email: str, password: str, role: str) -> User:
        existing = db.query(User).filter(User.email == email.lower().strip()).first()
        if existing is not None:
            raise EmailAlreadyRegisteredError(f"Email already registered: {email}")

        user = User(
            full_name=full_name.strip(),
            email=email.lower().strip(),
            hashed_password=hash_password(password),
            role=role,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    def authenticate(self, db: Session, email: str, password: str) -> User:
        user = db.query(User).filter(User.email == email.lower().strip()).first()
        if user is None or not verify_password(password, user.hashed_password):
            raise InvalidCredentialsError("Invalid email or password")
        return user

    @staticmethod
    def issue_token(user: User) -> str:
        return create_access_token(subject=user.id, extra_claims={"email": user.email, "role": user.role})
