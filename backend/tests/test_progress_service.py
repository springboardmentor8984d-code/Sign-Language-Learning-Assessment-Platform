from datetime import datetime, timezone

from app.database.models import AssessmentRecord, PracticeSession
from app.services.progress_service import ProgressService

# Real lesson ids (seeded content): A=1, B=2, C=3, Z=26
_SIGN_TO_LESSON_ID = {"A": 1, "B": 2, "C": 3, "Q": 17, "Z": 26}


def _insert_attempts(db, user_id, attempts):
    """
    Real AssessmentRecord rows, each attached to a real PracticeSession
    (required by the foreign key) - one session per distinct session_id
    referenced, or a single shared session if none is given.
    """
    sessions_created = {}
    for a in attempts:
        session_key = a.get("session_id", "default-session")
        if session_key not in sessions_created:
            session = PracticeSession(user_id=user_id, lesson_id=_SIGN_TO_LESSON_ID[a["expected_sign"]])
            db.add(session)
            db.flush()
            sessions_created[session_key] = session.id

        db.add(AssessmentRecord(
            session_id=sessions_created[session_key], user_id=user_id,
            lesson_id=_SIGN_TO_LESSON_ID[a["expected_sign"]],
            expected_gesture=a["expected_sign"], predicted_gesture=a.get("predicted_sign", a["expected_sign"]),
            is_correct=a["correct"], confidence=a.get("confidence"), feedback=a.get("feedback", []),
            created_at=datetime.fromisoformat(a["timestamp"]).replace(tzinfo=timezone.utc),
        ))
    db.flush()


def test_dashboard_with_no_attempts_returns_zeroed_shape(db_session, test_user):
    dashboard = ProgressService(db_session).get_dashboard(test_user["id"])
    assert dashboard["total_attempts"] == 0
    assert dashboard["accuracy_percent"] == 0.0
    assert dashboard["daily_practice_streak"] == 0


def test_dashboard_accuracy_percent(db_session, test_user):
    attempts = [
        {"expected_sign": "A", "correct": True, "confidence": 0.9, "timestamp": "2026-01-01T10:00:00"},
        {"expected_sign": "A", "correct": False, "confidence": 0.4, "timestamp": "2026-01-01T10:01:00"},
        {"expected_sign": "B", "correct": True, "confidence": 0.8, "timestamp": "2026-01-01T10:02:00"},
        {"expected_sign": "B", "correct": True, "confidence": 0.95, "timestamp": "2026-01-01T10:03:00"},
    ]
    _insert_attempts(db_session, test_user["id"], attempts)

    dashboard = ProgressService(db_session).get_dashboard(test_user["id"])
    assert dashboard["total_attempts"] == 4
    assert dashboard["accuracy_percent"] == 75.0  # 3 of 4 correct


def test_weakest_alphabet_is_lowest_accuracy_sign(db_session, test_user):
    attempts = [
        {"expected_sign": "A", "correct": True, "confidence": 0.9, "timestamp": "2026-01-01T10:00:00"},
        {"expected_sign": "A", "correct": True, "confidence": 0.9, "timestamp": "2026-01-01T10:01:00"},
        {"expected_sign": "Z", "correct": False, "confidence": 0.3, "timestamp": "2026-01-01T10:02:00"},
        {"expected_sign": "Z", "correct": False, "confidence": 0.3, "timestamp": "2026-01-01T10:03:00"},
    ]
    _insert_attempts(db_session, test_user["id"], attempts)

    dashboard = ProgressService(db_session).get_dashboard(test_user["id"])
    assert dashboard["weakest_alphabets"][0]["sign"] == "Z"
    assert dashboard["weakest_alphabets"][0]["accuracy"] == 0.0
    assert dashboard["strongest_alphabets"][0]["sign"] == "A"


def test_sign_accuracy_for_a_specific_sign(db_session, test_user):
    attempts = [
        {"expected_sign": "C", "correct": True, "confidence": 0.9, "timestamp": "2026-01-01T10:00:00"},
        {"expected_sign": "C", "correct": True, "confidence": 0.9, "timestamp": "2026-01-01T10:01:00"},
        {"expected_sign": "C", "correct": False, "confidence": 0.9, "timestamp": "2026-01-01T10:02:00"},
    ]
    _insert_attempts(db_session, test_user["id"], attempts)

    service = ProgressService(db_session)
    assert service.get_sign_accuracy(test_user["id"], "C") == round(2 / 3, 4)
    assert service.get_sign_accuracy(test_user["id"], "Q") == 0.0  # sign never attempted


def test_session_review_scopes_to_one_session_only(db_session, test_user):
    attempts = [
        {"session_id": "s1", "expected_sign": "A", "predicted_sign": "A", "correct": True,
         "confidence": 0.9, "feedback": [], "timestamp": "2026-01-01T10:00:00"},
        {"session_id": "s2", "expected_sign": "B", "predicted_sign": "C", "correct": False,
         "confidence": 0.4, "feedback": ["Incorrect Hand Shape"], "timestamp": "2026-01-01T10:01:00"},
    ]
    _insert_attempts(db_session, test_user["id"], attempts)

    # Look up the real session id PracticeSession got assigned for "s1"
    from app.database.models import PracticeSession
    real_session_id = db_session.query(PracticeSession).filter_by(lesson_id=1).first().id

    review = ProgressService(db_session).get_session_review(test_user["id"], real_session_id)
    assert review["overall_score_percent"] == 100.0
    assert review["correct_gestures"] == ["A"]
    assert review["incorrect_gestures"] == []


def test_bucketed_accuracy_improvement_trend():
    class _FakeAttempt:
        def __init__(self, correct):
            self.is_correct = correct

    chronological = [_FakeAttempt(False), _FakeAttempt(False), _FakeAttempt(True), _FakeAttempt(True)]
    trend = ProgressService._bucketed_accuracy(chronological, num_buckets=2)
    assert len(trend) == 2
    assert trend[0]["accuracy"] == 0.0
    assert trend[1]["accuracy"] == 1.0


def test_alphabet_coverage_with_no_attempts_has_no_unattempted_crash(db_session, test_user):
    dashboard = ProgressService(db_session).get_dashboard(test_user["id"])
    coverage = dashboard["alphabet_coverage"]
    assert coverage["attempted_letters"] == 0
    assert coverage["total_letters"] == 26
    assert len(coverage["unattempted_letters"]) == 26


def test_alphabet_coverage_distinguishes_attempted_from_unattempted(db_session, test_user):
    attempts = [
        {"expected_sign": "A", "correct": True, "confidence": 0.9, "timestamp": "2026-01-01T10:00:00"},
        {"expected_sign": "B", "correct": False, "confidence": 0.2, "timestamp": "2026-01-01T10:01:00"},
    ]
    _insert_attempts(db_session, test_user["id"], attempts)

    dashboard = ProgressService(db_session).get_dashboard(test_user["id"])
    coverage = dashboard["alphabet_coverage"]
    assert coverage["attempted_letters"] == 2
    assert "A" not in coverage["unattempted_letters"]
    assert "B" not in coverage["unattempted_letters"]
    assert "C" in coverage["unattempted_letters"]
    # Dynamic/unsupported letters (J, Z) are still real alphabet letters -
    # they show up as unattempted, not silently dropped or crashed on.
    assert "J" in coverage["unattempted_letters"]
    assert "Z" in coverage["unattempted_letters"]


def test_unattempted_letters_never_appear_in_weakest_list(db_session, test_user):
    """Phase 17: a letter with zero attempts must never be reported as
    'weak' just because it has no data."""
    attempts = [
        {"expected_sign": "A", "correct": True, "confidence": 0.9, "timestamp": "2026-01-01T10:00:00"},
    ]
    _insert_attempts(db_session, test_user["id"], attempts)

    dashboard = ProgressService(db_session).get_dashboard(test_user["id"])
    weak_signs = {w["sign"] for w in dashboard["weakest_alphabets"]}
    assert "Z" not in weak_signs  # never attempted - must not appear as "weak"
    assert "Q" not in weak_signs
