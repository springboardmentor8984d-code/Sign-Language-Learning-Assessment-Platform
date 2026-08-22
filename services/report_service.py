"""
Database-backed wrapper around scripts/report_generator.py.

Builds the DataFrame report_generator's compute_report_data() expects
(columns: is_correct, confidence_score, time_taken_sec, expected_gesture)
from this user's AssessmentRecord rows, instead of assessment_history.json.
"""
import os
from datetime import datetime

import pandas as pd
from sqlalchemy.orm import Session

from models import AssessmentRecord
from scripts.report_generator import (
    compute_report_data,
    write_json_report,
    write_excel_report,
    write_pdf_report,
)

REPORT_DIR = "reports"


def _load_dataframe(db: Session, user_id: int) -> pd.DataFrame:
    records = (
        db.query(AssessmentRecord)
        .filter(AssessmentRecord.user_id == user_id)
        .order_by(AssessmentRecord.timestamp)
        .all()
    )
    rows = [
        {
            "is_correct": r.is_correct,
            "confidence_score": r.confidence_score or 0.0,
            "time_taken_sec": (r.response_time_ms or 0.0) / 1000.0,
            "expected_gesture": r.expected_gesture,
        }
        for r in records
    ]
    return pd.DataFrame(rows)


def generate_report_file(db: Session, user_id: int, fmt: str) -> str:
    """fmt: one of 'json', 'xlsx', 'pdf'. Returns the path to the generated file.
    Raises ValueError if the user has no assessment history yet."""
    if fmt not in ("json", "xlsx", "pdf"):
        raise ValueError(f"Unsupported format: {fmt}")

    df = _load_dataframe(db, user_id)
    report_data, gesture_stats = compute_report_data(df)  # raises ValueError if empty

    user_dir = os.path.join(REPORT_DIR, f"user_{user_id}")
    os.makedirs(user_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(user_dir, f"assessment_report_{timestamp}.{fmt}")

    if fmt == "json":
        write_json_report(report_data, path)
    elif fmt == "xlsx":
        write_excel_report(report_data, gesture_stats, path)
    elif fmt == "pdf":
        write_pdf_report(report_data, path)

    return path
