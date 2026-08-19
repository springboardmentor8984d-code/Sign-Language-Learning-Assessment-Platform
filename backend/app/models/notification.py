from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey
from backend.app.database.base import Base


class Notification(Base):

    __tablename__ = "notifications"

    notification_id = Column(Integer, primary_key=True, autoincrement=True)

    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)

    title = Column(String(200), nullable=False)

    message = Column(Text, nullable=False)

    type = Column(String(50), default="INFO")

    is_read = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)
