from datetime import datetime
from pydantic import BaseModel


class SessionResponse(BaseModel):
    session_id: str
    lesson_id: int
    start_time: datetime
    end_time: datetime | None = None
    num_attempts: int
