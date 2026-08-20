"""
Report Service.
DB-backed performance metrics and reporting source of truth.
Queries practice_sessions and practice_attempts tables in MySQL database.
"""

import os
import json
from datetime import datetime
from typing import Dict, List, Any
from sqlalchemy.orm import Session

from backend.app.models.user import User
from backend.app.models.practice_session import PracticeSession
from backend.app.models.practice_attempt import PracticeAttempt


class ReportService:
    def __init__(self, json_attempts_path: str = None):
        if json_attempts_path is None:
            json_attempts_path = os.path.join(
                os.path.dirname(__file__),
                "..",
                "ai",
                "data",
                "practice_attempts.json"
            )
        self.json_attempts_path = os.path.abspath(json_attempts_path)

    def sync_json_attempts_to_db(self, db: Session, user: User):
        """
        Migrates/syncs any matching attempts from practice_attempts.json to MySQL database
        if the DB currently has fewer attempts than the JSON file for this user or 'Learner'.
        """
        if not os.path.exists(self.json_attempts_path):
            return

        try:
            with open(self.json_attempts_path, "r", encoding="utf-8") as f:
                json_attempts = json.load(f)
        except Exception:
            return

        # Find attempts matching user's full_name or email
        user_names = {user.full_name.strip().lower(), user.email.strip().lower()}
        if "aravinthaa" in user.full_name.strip().lower() or "aravinthaa" in user.email.strip().lower():
            user_names.add("aravinthaa")
            user_names.add("learner")
        user_json_attempts = [
            att for att in json_attempts
            if str(att.get("student", "")).strip().lower() in user_names
        ]

        if not user_json_attempts:
            return

        # Count DB attempts for user
        db_attempts_count = (
            db.query(PracticeAttempt)
            .join(PracticeSession, PracticeAttempt.session_id == PracticeSession.session_id)
            .filter(PracticeSession.user_id == user.user_id)
            .count()
        )

        # If DB is missing attempts that exist in JSON, sync them into DB
        if db_attempts_count < len(user_json_attempts):
            # Ensure a session exists in DB
            session = (
                db.query(PracticeSession)
                .filter(PracticeSession.user_id == user.user_id)
                .order_by(PracticeSession.session_id.desc())
                .first()
            )
            if not session:
                session = PracticeSession(
                    user_id=user.user_id,
                    lesson_id=None,
                    start_time=datetime.utcnow(),
                    status="COMPLETED",
                    attempts=0
                )
                db.add(session)
                db.commit()
                db.refresh(session)

            # Insert missing attempts
            new_db_attempts = []
            missing_items = user_json_attempts[db_attempts_count:]
            for att in missing_items:
                exp_sign = att.get("expected_gesture") or "A"
                pred_sign = att.get("predicted_gesture") or "A"
                conf = float(att.get("confidence", 0.0))
                proc_time = float(att.get("inference_time_ms", 0.0))
                correct = bool(att.get("correct", False))
                ts_str = att.get("timestamp")
                try:
                    ts = datetime.fromisoformat(ts_str) if ts_str else datetime.utcnow()
                except Exception:
                    ts = datetime.utcnow()

                attempt_record = PracticeAttempt(
                    session_id=session.session_id,
                    expected_sign=exp_sign,
                    predicted_sign=pred_sign,
                    confidence=conf,
                    processing_time=proc_time,
                    is_correct=correct,
                    created_at=ts
                )
                new_db_attempts.append(attempt_record)

            if new_db_attempts:
                db.add_all(new_db_attempts)
                session.attempts = (session.attempts or 0) + len(new_db_attempts)
                db.commit()

    def generate_performance_report(self, db: Session, user: User) -> Dict[str, Any]:
        """
        Generates comprehensive performance report from MySQL Database records.
        Primary source of truth is MySQL DB.
        """
        # Sync any legacy/offline JSON attempts to DB
        self.sync_json_attempts_to_db(db, user)

        # Query all attempts belonging to the user
        attempts_rows = (
            db.query(PracticeAttempt, PracticeSession)
            .join(PracticeSession, PracticeAttempt.session_id == PracticeSession.session_id)
            .filter(PracticeSession.user_id == user.user_id)
            .order_by(PracticeAttempt.created_at.asc())
            .all()
        )

        attempts_list = [att for att, sess in attempts_rows]
        total_attempts = len(attempts_list)

        if total_attempts == 0:
            return {
                "student": user.full_name,
                "user_id": user.user_id,
                "email": user.email,
                "total_attempts": 0,
                "correct": 0,
                "incorrect": 0,
                "accuracy": 0.0,
                "average_confidence": 0.0,
                "average_inference_time_ms": 0.0,
                "alphabet_performance": {},
                "weak_alphabets": [],
                "session_history": [],
                "attempt_history": []
            }

        correct_cnt = sum(1 for a in attempts_list if a.is_correct)
        incorrect_cnt = total_attempts - correct_cnt
        accuracy = round((correct_cnt / total_attempts) * 100.0, 2)
        avg_confidence = round(sum(a.confidence for a in attempts_list) / total_attempts, 4)
        avg_inference = round(sum(a.processing_time for a in attempts_list) / total_attempts, 2)

        # Alphabet breakdown
        alphabet_data: Dict[str, Dict[str, Any]] = {}
        for a in attempts_list:
            sign = (a.expected_sign or a.predicted_sign or "UNKNOWN").upper()
            if sign not in alphabet_data:
                alphabet_data[sign] = {
                    "attempts": 0,
                    "correct": 0,
                    "incorrect": 0,
                    "total_confidence": 0.0,
                    "total_inference_ms": 0.0
                }
            alphabet_data[sign]["attempts"] += 1
            if a.is_correct:
                alphabet_data[sign]["correct"] += 1
            else:
                alphabet_data[sign]["incorrect"] += 1
            alphabet_data[sign]["total_confidence"] += (a.confidence or 0.0)
            alphabet_data[sign]["total_inference_ms"] += (a.processing_time or 0.0)

        weak_alphabets = []
        for sign, d in alphabet_data.items():
            att_c = d["attempts"]
            cor_c = d["correct"]
            acc = round((cor_c / att_c) * 100.0, 2) if att_c > 0 else 0.0
            d["accuracy"] = acc
            d["average_confidence"] = round(d["total_confidence"] / att_c, 4) if att_c > 0 else 0.0
            d["average_inference_time_ms"] = round(d["total_inference_ms"] / att_c, 2) if att_c > 0 else 0.0
            del d["total_confidence"]
            del d["total_inference_ms"]

            if acc < 70.0:
                weak_alphabets.append(sign)

        # Query session history
        sessions_query = (
            db.query(PracticeSession)
            .filter(PracticeSession.user_id == user.user_id)
            .order_by(PracticeSession.start_time.asc())
            .all()
        )

        session_history = []
        for s in sessions_query:
            s_attempts = [a for a, sess in attempts_rows if sess.session_id == s.session_id]
            s_total = len(s_attempts)
            s_correct = sum(1 for a in s_attempts if a.is_correct)
            s_incorrect = s_total - s_correct
            s_acc = round((s_correct / s_total) * 100.0, 2) if s_total > 0 else 0.0
            s_conf = round(sum(a.confidence for a in s_attempts) / s_total, 4) if s_total > 0 else 0.0

            start_iso = s.start_time.isoformat() if s.start_time else ""
            end_iso = s.end_time.isoformat() if s.end_time else ""
            duration_s = 0
            if s.start_time and s.end_time:
                duration_s = int((s.end_time - s.start_time).total_seconds())

            session_history.append({
                "session_id": s.session_id,
                "start_time": start_iso,
                "end_time": end_iso,
                "duration_seconds": duration_s,
                "status": s.status,
                "attempts": s_total,
                "correct": s_correct,
                "incorrect": s_incorrect,
                "accuracy": s_acc,
                "average_confidence": s_conf
            })

        attempt_history = []
        for a in attempts_list:
            attempt_history.append({
                "attempt_id": a.attempt_id,
                "session_id": a.session_id,
                "expected_sign": a.expected_sign or "",
                "predicted_sign": a.predicted_sign or "",
                "correct": bool(a.is_correct),
                "confidence": a.confidence,
                "processing_time_ms": a.processing_time,
                "created_at": a.created_at.isoformat() if a.created_at else ""
            })

        return {
            "student": user.full_name,
            "user_id": user.user_id,
            "email": user.email,
            "total_attempts": total_attempts,
            "correct": correct_cnt,
            "incorrect": incorrect_cnt,
            "accuracy": accuracy,
            "average_confidence": avg_confidence,
            "average_inference_time_ms": avg_inference,
            "alphabet_performance": alphabet_data,
            "weak_alphabets": sorted(weak_alphabets),
            "session_history": session_history,
            "attempt_history": attempt_history
        }
