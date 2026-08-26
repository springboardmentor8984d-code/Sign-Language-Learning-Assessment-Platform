"""
backend/app/models.py

Real database tables. Every row here represents something that actually
happened (a real registration, a real practice attempt with a real
model prediction, a real certificate issuance) - nothing here is
seeded with fake demo data.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, Boolean, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from app.db import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, default="user", nullable=False)  # "user" or "admin"
    created_at = Column(DateTime, default=utcnow)

    attempts = relationship("PracticeAttempt", back_populates="user")
    certificates = relationship("Certificate", back_populates="user")


class PracticeAttempt(Base):
    __tablename__ = "practice_attempts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    course = Column(String, nullable=False)   # "asl_alphabet" or "wlasl_words"
    item = Column(String, nullable=False)     # e.g. "A" or "bowling"
    predicted = Column(String, nullable=False)
    correct = Column(Boolean, nullable=False)
    confidence = Column(Float, nullable=False)
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="attempts")


class Certificate(Base):
    __tablename__ = "certificates"

    id = Column(Integer, primary_key=True, index=True)
    certificate_uid = Column(String, unique=True, default=lambda: uuid.uuid4().hex, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    course = Column(String, nullable=False)
    issued_at = Column(DateTime, default=utcnow)
    pdf_path = Column(String, nullable=False)

    user = relationship("User", back_populates="certificates")
