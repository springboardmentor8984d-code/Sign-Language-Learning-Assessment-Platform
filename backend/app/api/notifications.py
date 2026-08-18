from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime

from app.db.session import get_db
from app.models.course import Notification
from app.db.models import User

router = APIRouter()

class NotificationCreate(BaseModel):
    user_id: int
    title: str
    message: str
    category: str = "STREAK_REMINDER"


@router.get("/")
def get_user_notifications(user_id: Optional[int] = 1, role: Optional[str] = None, db: Session = Depends(get_db)):
    notes = db.query(Notification).filter(Notification.user_id == user_id).order_by(Notification.created_at.desc()).all()
    if not notes:
        if role and role != "Learner":
            return []
        # Starter default notifications including daily practice reminders
        return [
          {
            "id": 1,
            "title": "Daily Practice Reminder!",
            "message": "Don't break your 7-day streak! Complete today's 10-minute ASL practice to maintain your momentum.",
            "category": "STREAK_REMINDER",
            "is_read": False,
            "created_at": datetime.utcnow().isoformat()
          },
          {
            "id": 2,
            "title": "New Course Catalog Added",
            "message": "'Essential Conversational Signs' and 'Emergency & Help Signs' starter tracks are now live.",
            "category": "COURSE_UPDATE",
            "is_read": False,
            "created_at": datetime.utcnow().isoformat()
          },
          {
            "id": 3,
            "title": "Practice Sandbox Ready",
            "message": "Camera-based sign practice is ready in your Practice Sandbox.",
            "category": "FEATURE_ALERT",
            "is_read": True,
            "created_at": datetime.utcnow().isoformat()
          }
        ]

    return [
        {
            "id": n.id,
            "title": n.title,
            "message": n.message,
            "category": n.category,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat() if n.created_at else None
        } for n in notes
    ]


@router.post("/", status_code=status.HTTP_201_CREATED)
def create_notification(note_in: NotificationCreate, db: Session = Depends(get_db)):
    note = Notification(
        user_id=note_in.user_id,
        title=note_in.title,
        message=note_in.message,
        category=note_in.category
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@router.post("/{notification_id}/read")
def mark_notification_read(notification_id: int, db: Session = Depends(get_db)):
    note = db.query(Notification).filter(Notification.id == notification_id).first()
    if note:
        note.is_read = True
        db.commit()
    return {"status": "success", "message": "Notification marked as read"}
