from datetime import datetime

from backend.app.schemas.session import PracticeSession


class SessionService:

    def __init__(self):

        self.sessions = []
        self.next_session_id = 1

    def start_session(self, lesson_id: int):

        session = PracticeSession(
            session_id=self.next_session_id,
            lesson_id=lesson_id,
            start_time=datetime.now().isoformat(),
            end_time=None,
            attempts=0
        )

        self.sessions.append(session)

        self.next_session_id += 1

        return session

    def end_session(self, session_id: int):

        for session in self.sessions:

            if session.session_id == session_id:

                session.end_time = datetime.now().isoformat()

                return session

        return None

    def increment_attempt(self, session_id: int):

        for session in self.sessions:

            if session.session_id == session_id:

                session.attempts += 1

                return session

        return None

    def get_all_sessions(self):

        return self.sessions

    def get_session(self, session_id: int):

        for session in self.sessions:

            if session.session_id == session_id:
                return session

        return None