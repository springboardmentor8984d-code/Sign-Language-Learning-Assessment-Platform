"""
base.py
---------
Sprint 3 / Phase 4: the shared declarative base every ORM model
inherits from (see models.py).

The naming_convention is not decoration - without it, SQLAlchemy lets
the database driver pick constraint names, which come out different
(or unnamed) depending on how a table was created. Alembic's
autogenerate diffs constraints by name, so without a fixed convention,
every future `alembic revision --autogenerate` would show spurious
rename/drop-and-recreate noise for constraints that didn't actually
change. This is a one-time decision that has to be made before the
first migration, not something to retrofit later.
"""

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
