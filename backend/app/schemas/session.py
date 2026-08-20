from pydantic import BaseModel


class PracticeSession(BaseModel):
    session_id: int
    lesson_id: int
    start_time: str
    end_time: str | None = None
    attempts: int = 0