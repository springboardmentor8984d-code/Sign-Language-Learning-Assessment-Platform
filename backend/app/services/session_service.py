"""
session_service.py

Tracks "practice sessions" - one per learning attempt. For now,
sessions live in memory and are also written through to a JSON file
so they survive a server restart. Later this moves to a real
database, but nothing calling into this service will need to change -
that's the whole point of putting it behind a service class instead
of scattering session logic across routers.
"""

import json
import time
import uuid
from pathlib import Path
from typing import Optional


class SessionService:
    def __init__(self, storage_path: Optional[Path] = None):
        self._sessions: dict[str, dict] = {}
        self._storage_path = storage_path or (
            Path(__file__).resolve().parent.parent / "data" / "sessions.json"
        )
        self._storage_path.parent.mkdir(parents=True, exist_ok=True)
        self._load()

    def start_session(self, lesson_id: int, student_id: str = "learner_001", auto_next: bool = True) -> dict:
        session_id = str(uuid.uuid4())
        now = time.time()
        session = {
            "session_id": session_id,
            "student_id": student_id,
            "lesson_id": lesson_id,
            "current_lesson_id": lesson_id,
            "current_lesson_started_at": now,
            "auto_next": auto_next,
            "start_time": now,
            "end_time": None,
            "attempts": 0,
            "correct_attempts": 0,
        }
        self._sessions[session_id] = session
        self._save()
        return session

    def record_attempt(self, session_id: str, correct: bool = False) -> Optional[dict]:
        session = self._sessions.get(session_id)
        if session is None:
            return None
        session["attempts"] += 1
        if "correct_attempts" not in session:
            session["correct_attempts"] = 0
        if correct:
            session["correct_attempts"] += 1
        self._save()
        return session

    def end_session(self, session_id: str) -> Optional[dict]:
        session = self._sessions.get(session_id)
        if session is None:
            return None
        session["end_time"] = time.time()
        self._save()
        return session

    def get_session(self, session_id: str) -> Optional[dict]:
        return self._sessions.get(session_id)

    def advance_lesson(self, session_id: str, next_lesson_id: int) -> Optional[dict]:
        session = self._sessions.get(session_id)
        if session is None:
            return None
        session["current_lesson_id"] = next_lesson_id
        session["current_lesson_started_at"] = time.time()
        self._save()
        return session

    def time_since_lesson_shown(self, session: dict) -> float:
        started_at = session.get("current_lesson_started_at")
        if started_at is None:
            started_at = session.get("start_time", time.time())
        return time.time() - started_at

    def session_accuracy(self, session: dict) -> float:
        attempts = session.get("attempts", 0)
        if attempts == 0:
            return 0.0
        return round(100 * session.get("correct_attempts", 0) / attempts, 2)

    def _save(self):
        with open(self._storage_path, "w", encoding="utf-8") as f:
            json.dump(self._sessions, f, indent=2)

    def _load(self):
        if self._storage_path.exists():
            try:
                with open(self._storage_path, "r", encoding="utf-8") as f:
                    self._sessions = json.load(f)
            except (json.JSONDecodeError, OSError):
                self._sessions = {}