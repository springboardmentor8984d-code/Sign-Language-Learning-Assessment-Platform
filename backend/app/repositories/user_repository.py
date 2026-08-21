"""
user_repository.py
---------------------
Sprint 3 / Phase 10: all direct database access for users lives here -
routers and services call these methods, never build a `select(User)`
themselves. Every query is parameterized through SQLAlchemy's query
builder (Phase 26) - there is no raw SQL string concatenation anywhere
in this file.
"""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.models import User, UserRole


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: str) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        return self.db.execute(select(User).where(User.email == email)).scalar_one_or_none()

    def email_exists(self, email: str) -> bool:
        return self.get_by_email(email) is not None

    def create(self, *, email: str, name: str, password_hash: str, role: UserRole = UserRole.learner) -> User:
        user = User(email=email, name=name, password_hash=password_hash, role=role)
        self.db.add(user)
        self.db.flush()  # populate user.id/created_at without committing the caller's transaction
        return user

    def update_password_hash(self, user: User, new_hash: str) -> None:
        user.password_hash = new_hash
        self.db.flush()

    # ---- Sprint 4 / Phase 15: admin user management ----

    def list_users(self, *, page: int = 1, page_size: int = 20, role: UserRole | None = None) -> tuple[list[User], int]:
        """Paginated user listing for GET /admin/users. Returns (rows, total_count)."""
        page = max(page, 1)
        page_size = max(1, min(page_size, 100))

        base = select(User)
        count_query = select(func.count()).select_from(User)
        if role is not None:
            base = base.where(User.role == role)
            count_query = count_query.where(User.role == role)

        total = self.db.execute(count_query).scalar_one()
        rows = self.db.execute(
            base.order_by(User.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        ).scalars().all()
        return list(rows), total

    def update_role(self, user: User, new_role: UserRole) -> User:
        user.role = new_role
        self.db.flush()
        return user

    def update_active_status(self, user: User, is_active: bool) -> User:
        user.is_active = is_active
        self.db.flush()
        return user

    def count_administrators(self) -> int:
        return self.db.execute(
            select(func.count()).select_from(User).where(User.role == UserRole.administrator, User.is_active.is_(True))
        ).scalar_one()
