"""
report_export_service.py
---------------------------
Task 2 (Monday), Assessment Report Generator - export formats.

Takes the summary dict from ProgressService.get_assessment_report()
and writes it out as JSON (mandatory), and PDF / Excel (bonus).
"""

import json
from pathlib import Path

from fpdf import FPDF
from openpyxl import Workbook
from openpyxl.styles import Font

_DEFAULT_REPORTS_DIR = Path(__file__).resolve().parents[3] / "reports"


class ReportExportService:
    def __init__(self, reports_dir: Path | None = None):
        self.reports_dir = reports_dir or _DEFAULT_REPORTS_DIR
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def export_json(self, report: dict, filename: str = "assessment_report.json") -> Path:
        path = self.reports_dir / filename
        with open(path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)
        return path

    def export_pdf(self, report: dict, filename: str = "assessment_report.pdf") -> Path:
        path = self.reports_dir / filename

        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 16)
        pdf.cell(0, 10, "Assessment Report", ln=True)
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 8, f"Generated at: {report.get('generated_at', '')}", ln=True)
        pdf.ln(4)

        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "Summary", ln=True)
        pdf.set_font("Helvetica", "", 10)
        summary_rows = [
            ("Total attempts", report.get("total_assessment_attempts")),
            ("Correct attempts", report.get("correct_attempts")),
            ("Incorrect attempts", report.get("incorrect_attempts")),
            ("Overall score (%)", report.get("overall_assessment_score_percent")),
            ("Average confidence", report.get("average_confidence")),
            ("Average response time (s)", report.get("average_response_time_seconds")),
        ]
        for label, value in summary_rows:
            pdf.cell(0, 7, f"{label}: {value}", ln=True)

        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "Gesture-wise Performance", ln=True)
        pdf.set_font("Helvetica", "", 10)
        for sign, accuracy in report.get("gesture_wise_performance", {}).items():
            pdf.cell(0, 6, f"  {sign}: {accuracy * 100:.1f}%", ln=True)

        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "Most Difficult Gestures", ln=True)
        pdf.set_font("Helvetica", "", 10)
        for entry in report.get("most_difficult_gestures", []):
            pdf.cell(0, 6, f"  {entry['sign']}: {entry['accuracy'] * 100:.1f}% accuracy", ln=True)

        pdf.ln(4)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "Improvement Trend", ln=True)
        pdf.set_font("Helvetica", "", 10)
        for entry in report.get("improvement_trend", []):
            pdf.cell(0, 6, f"  Attempts {entry['attempts_range']}: {entry['accuracy'] * 100:.1f}% accuracy", ln=True)

        pdf.output(str(path))
        return path

    def export_excel(self, report: dict, filename: str = "assessment_report.xlsx") -> Path:
        path = self.reports_dir / filename
        wb = Workbook()

        summary_sheet = wb.active
        summary_sheet.title = "Summary"
        summary_sheet.append(["Metric", "Value"])
        summary_sheet["A1"].font = Font(bold=True)
        summary_sheet["B1"].font = Font(bold=True)
        for label, value in [
            ("Total attempts", report.get("total_assessment_attempts")),
            ("Correct attempts", report.get("correct_attempts")),
            ("Incorrect attempts", report.get("incorrect_attempts")),
            ("Overall score (%)", report.get("overall_assessment_score_percent")),
            ("Average confidence", report.get("average_confidence")),
            ("Average response time (s)", report.get("average_response_time_seconds")),
        ]:
            summary_sheet.append([label, value])

        gesture_sheet = wb.create_sheet("Gesture-wise Performance")
        gesture_sheet.append(["Sign", "Accuracy"])
        for sign, accuracy in report.get("gesture_wise_performance", {}).items():
            gesture_sheet.append([sign, accuracy])

        difficult_sheet = wb.create_sheet("Most Difficult Gestures")
        difficult_sheet.append(["Sign", "Accuracy"])
        for entry in report.get("most_difficult_gestures", []):
            difficult_sheet.append([entry["sign"], entry["accuracy"]])

        trend_sheet = wb.create_sheet("Improvement Trend")
        trend_sheet.append(["Attempts Range", "Accuracy"])
        for entry in report.get("improvement_trend", []):
            trend_sheet.append([entry["attempts_range"], entry["accuracy"]])

        wb.save(path)
        return path

    def export_all(self, report: dict, prefix: str = "assessment_report") -> dict:
        return {
            "json": str(self.export_json(report, filename=f"{prefix}.json")),
            "pdf": str(self.export_pdf(report, filename=f"{prefix}.pdf")),
            "excel": str(self.export_excel(report, filename=f"{prefix}.xlsx")),
        }
