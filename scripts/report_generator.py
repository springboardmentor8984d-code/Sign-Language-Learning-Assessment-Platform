import json
import os
import time
import pandas as pd
from fpdf import FPDF
from datetime import datetime

RECORD_FILE = "assessment_history.json"
REPORT_DIR = "reports"


# ============================================================
# Reusable core (used by both the original CLI script below AND
# services/report_service.py, which sources `df` from the database
# instead of assessment_history.json). Extracted so the metric
# calculations only exist in one place.
# ============================================================

def compute_report_data(df: pd.DataFrame):
    """Takes a DataFrame with columns [is_correct, confidence_score,
    time_taken_sec, expected_gesture] and returns (report_data dict,
    gesture_stats DataFrame). Raises ValueError on an empty DataFrame."""
    if df.empty:
        raise ValueError("No assessment data to report on.")

    total_attempts = len(df)
    correct_attempts = int(df['is_correct'].sum())
    incorrect_attempts = total_attempts - correct_attempts
    overall_score = round((correct_attempts / total_attempts) * 100, 2)
    avg_confidence = round(df['confidence_score'].mean() * 100, 2)
    avg_response_time = round(df['time_taken_sec'].mean(), 3)

    gesture_stats = df.groupby('expected_gesture')['is_correct'].agg(['count', 'sum']).reset_index()
    gesture_stats['accuracy'] = (gesture_stats['sum'] / gesture_stats['count']) * 100
    gesture_stats = gesture_stats.sort_values(by='accuracy')

    most_difficult = gesture_stats.head(3)['expected_gesture'].tolist()

    half_point = total_attempts // 2
    if total_attempts > 1:
        first_half_acc = df.iloc[:half_point]['is_correct'].mean() * 100
        second_half_acc = df.iloc[half_point:]['is_correct'].mean() * 100
        improvement = round(second_half_acc - first_half_acc, 2)
    else:
        improvement = 0.0

    report_data = {
        "report_generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_assessment_attempts": total_attempts,
        "correct_attempts": correct_attempts,
        "incorrect_attempts": incorrect_attempts,
        "overall_assessment_score_percent": overall_score,
        "average_confidence_percent": avg_confidence,
        "average_response_time_sec": avg_response_time,
        "most_difficult_gestures": most_difficult,
        "improvement_across_attempts_percent": improvement,
        "gesture_performance": gesture_stats.to_dict(orient='records'),
    }
    return report_data, gesture_stats


def write_json_report(report_data: dict, path: str):
    with open(path, 'w') as f:
        json.dump(report_data, f, indent=4)


def write_excel_report(report_data: dict, gesture_stats: pd.DataFrame, path: str):
    with pd.ExcelWriter(path, engine='openpyxl') as writer:
        pd.DataFrame([report_data]).drop(
            columns=['gesture_performance', 'most_difficult_gestures']
        ).to_excel(writer, sheet_name="Summary", index=False)
        gesture_stats.to_excel(writer, sheet_name="Gesture Performance", index=False)


def write_pdf_report(report_data: dict, path: str):
    from fpdf import XPos, YPos

    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)

    pdf.set_font("Helvetica", 'B', 16)
    pdf.cell(200, 10, text="Sign Accuracy Assessment Report", new_x=XPos.LMARGIN, new_y=YPos.NEXT, align='C')
    pdf.ln(10)

    pdf.set_font("Helvetica", size=12)
    lines = [
        f"Total Attempts: {report_data['total_assessment_attempts']}",
        f"Correct: {report_data['correct_attempts']} | Incorrect: {report_data['incorrect_attempts']}",
        f"Overall Score: {report_data['overall_assessment_score_percent']}%",
        f"Average Confidence: {report_data['average_confidence_percent']}%",
        f"Average Response Time: {report_data['average_response_time_sec']} sec",
        f"Improvement Over Time: {report_data['improvement_across_attempts_percent']}%",
        f"Most Difficult Gestures: {', '.join(report_data['most_difficult_gestures'])}",
    ]
    for line in lines:
        pdf.cell(200, 10, text=line, new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.output(path)


# ============================================================
# Original CLI entry point — unchanged behavior, now implemented
# on top of the reusable functions above instead of duplicating them.
# ============================================================

def generate_assessment_report():
    if not os.path.exists(RECORD_FILE):
        print("No assessment records found! Run assessment_engine.py first.")
        return

    with open(RECORD_FILE, 'r') as f:
        records = json.load(f)

    df = pd.DataFrame(records)
    try:
        report_data, gesture_stats = compute_report_data(df)
    except ValueError:
        print("No data in records file.")
        return

    os.makedirs(REPORT_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    json_path = f"{REPORT_DIR}/assessment_report_{timestamp}.json"
    write_json_report(report_data, json_path)
    print(f"✅ Mandatory JSON Report Generated: {json_path}")

    excel_path = f"{REPORT_DIR}/assessment_report_{timestamp}.xlsx"
    write_excel_report(report_data, gesture_stats, excel_path)
    print(f"⭐ Bonus Excel Report Generated: {excel_path}")

    pdf_path = f"{REPORT_DIR}/assessment_report_{timestamp}.pdf"
    write_pdf_report(report_data, pdf_path)
    print(f"⭐ Bonus PDF Report Generated: {pdf_path}")
    print("\nAll reports successfully saved in the /reports directory!")


if __name__ == "__main__":
    generate_assessment_report()
