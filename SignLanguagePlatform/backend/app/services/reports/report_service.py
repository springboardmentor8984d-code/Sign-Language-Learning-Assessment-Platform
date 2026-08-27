"""
ReportService -- generates downloadable progress reports in JSON, PDF, or
Excel from the same analytics summary used by the Analytics Dashboard, so
the numbers a learner sees on-screen and in their exported report always
match exactly.
"""

from __future__ import annotations

import io
import json
import uuid
from collections import Counter, defaultdict
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from app.models.attempt import Attempt
from app.services.analytics.analytics_service import AnalyticsService
from app.services.analytics.recommendation_service import RecommendationService


class ReportService:
    def __init__(
        self,
        analytics_service: AnalyticsService | None = None,
        recommendation_service: RecommendationService | None = None,
    ):
        self.analytics_service = analytics_service or AnalyticsService()
        self.recommendation_service = recommendation_service or RecommendationService()

    def generate(self, db, user_id: str, user_name: str, fmt: str) -> Tuple[bytes, str, str]:
        """Returns (file_bytes, filename, media_type)."""
        generated_at = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

        if fmt == "json":
            summary = self.analytics_service.get_summary(db, user_id)
            payload = {"user": user_name, "generated_at": datetime.utcnow().isoformat(), **summary}
            data = json.dumps(payload, indent=2).encode("utf-8")
            return data, f"progress_report_{generated_at}.json", "application/json"

        if fmt == "excel":
            summary = self.analytics_service.get_summary(db, user_id)
            return self._generate_excel(summary, user_name, generated_at)

        if fmt == "pdf":
            return self._generate_professional_pdf(db, user_id, user_name, generated_at)

        if fmt == "assessment_json":
            report = self.generate_assessment_report(db, user_id)
            payload = {"user": user_name, "generated_at": datetime.utcnow().isoformat(), **report}
            data = json.dumps(payload, indent=2).encode("utf-8")
            return data, f"assessment_report_{generated_at}.json", "application/json"

        raise ValueError(f"Unsupported report format: {fmt}")

    # ------------------------------------------------------------------ #
    # Assessment Report Generator (mentor requirement #22) -- built
    # entirely from real `attempts` rows. Nullable extended columns

    # (populated only by the real-time pipeline) are skipped gracefully
    # for legacy/manual-flow rows rather than fabricated.
    # ------------------------------------------------------------------ #
    def generate_assessment_report(self, db, user_id: str) -> dict:
        attempts: List[Attempt] = (
            db.query(Attempt)
            .filter(Attempt.user_id == user_id)
            .order_by(Attempt.created_at.asc())
            .all()
        )

        total_attempts = len(attempts)
        correct_attempts = [a for a in attempts if a.is_correct]
        incorrect_attempts = [a for a in attempts if not a.is_correct]

        overall_scores = [a.overall_assessment_score for a in attempts if a.overall_assessment_score is not None]
        overall_score = (
            round(sum(overall_scores) / len(overall_scores), 2)
            if overall_scores
            else round((len(correct_attempts) / total_attempts) * 100.0, 2)
            if total_attempts
            else 0.0
        )

        average_confidence = self._safe_avg([a.confidence for a in attempts])
        average_inference_latency_ms = self._safe_avg([a.inference_time for a in attempts]) * 1000.0
        completion_times = [a.completion_time for a in attempts if a.completion_time is not None]
        average_gesture_completion_time_seconds = self._safe_avg(completion_times) if completion_times else None
        stability_scores = [a.gesture_stability_score for a in attempts if a.gesture_stability_score is not None]
        average_stability_score = self._safe_avg(stability_scores) if stability_scores else None

        gesture_performance = self._gesture_performance(attempts)
        most_difficult_gestures = sorted(gesture_performance, key=lambda g: g["accuracy"])[:5]

        mistake_counter: Counter = Counter()
        common_feedback_counter: Counter = Counter()
        for a in incorrect_attempts:
            mistake_counter[f"{a.expected_label} -> {a.predicted_label}"] += 1
            if a.feedback_json:
                try:
                    for item in json.loads(a.feedback_json):
                        msg = item.get("message") if isinstance(item, dict) else None
                        if msg:
                            common_feedback_counter[msg] += 1
                except (ValueError, TypeError):
                    pass

        common_mistakes = [{"mistake": m, "count": c} for m, c in mistake_counter.most_common(10)]
        common_feedback = [{"message": m, "count": c} for m, c in common_feedback_counter.most_common(10)]

        improvement_across_attempts = [
            {
                "attempt_number": i + 1,
                "is_correct": a.is_correct,
                "score": (
                    a.overall_assessment_score
                    if a.overall_assessment_score is not None
                    else (100.0 if a.is_correct else 0.0)
                ),
                "confidence": a.stable_confidence if a.stable_confidence is not None else a.confidence,
                "created_at": a.created_at.isoformat(),
            }
            for i, a in enumerate(attempts)
        ]

        return {
            "summary": {
                "total_attempts": total_attempts,
                "correct_attempts": len(correct_attempts),
                "incorrect_attempts": len(incorrect_attempts),
                "overall_score": overall_score,
                "average_confidence": round(average_confidence, 4),
                "average_inference_latency_ms": round(average_inference_latency_ms, 2),
                "average_gesture_completion_time_seconds": (
                    round(average_gesture_completion_time_seconds, 2)
                    if average_gesture_completion_time_seconds is not None
                    else None
                ),
                "average_stability_score": (
                    round(average_stability_score, 2) if average_stability_score is not None else None
                ),
            },
            "gesture_performance": gesture_performance,
            "most_difficult_gestures": most_difficult_gestures,
            "common_mistakes": common_mistakes,
            "common_feedback": common_feedback,
            "improvement_across_attempts": improvement_across_attempts,
        }

    @staticmethod
    def _safe_avg(values: List[float]) -> float:
        values = [v for v in values if v is not None]
        return (sum(values) / len(values)) if values else 0.0

    @staticmethod
    def _gesture_performance(attempts: List[Attempt]) -> List[dict]:
        buckets: Dict[str, Dict[str, float]] = defaultdict(lambda: {"attempts": 0, "correct": 0})
        for a in attempts:
            buckets[a.expected_label]["attempts"] += 1
            if a.is_correct:
                buckets[a.expected_label]["correct"] += 1
        return [
            {
                "label": label,
                "attempts": int(counts["attempts"]),
                "correct": int(counts["correct"]),
                "accuracy": round((counts["correct"] / counts["attempts"]) * 100.0, 1)
                if counts["attempts"]
                else 0.0,
            }
            for label, counts in buckets.items()
        ]

    # ------------------------------------------------------------------ #
    @staticmethod
    def _generate_excel(summary: dict, user_name: str, generated_at: str) -> Tuple[bytes, str, str]:
        from openpyxl import Workbook

        wb = Workbook()

        ws = wb.active
        ws.title = "Summary"
        ws.append(["Learner", user_name])
        ws.append(["Generated At", datetime.utcnow().isoformat()])
        ws.append([])
        ws.append(["Metric", "Value"])
        ws.append(["Total Attempts", summary["total_attempts"]])
        ws.append(["Overall Accuracy", f"{summary['overall_accuracy']*100:.1f}%"])
        ws.append(["Average Confidence", f"{summary['average_confidence']*100:.1f}%"])
        ws.append(["Today's Accuracy", f"{summary['todays_accuracy']*100:.1f}%"])
        ws.append(["Practice Sessions", summary["practice_sessions"]])
        ws.append(["Daily Streak", summary["daily_streak"]])

        ws2 = wb.create_sheet("Per-Letter Stats")
        ws2.append(["Label", "Attempts", "Correct", "Accuracy"])
        for row in summary["weakest_letters"] + summary["strongest_letters"]:
            ws2.append([row["label"], row["attempts"], row["correct"], f"{row['accuracy']*100:.1f}%"])

        ws3 = wb.create_sheet("Recent Attempts")
        ws3.append(["Expected", "Predicted", "Confidence", "Correct", "Timestamp"])
        for a in summary["recent_attempts"]:
            ws3.append(
                [a["expected_label"], a["predicted_label"], f"{a['confidence']*100:.1f}%", a["is_correct"], a["created_at"]]
            )

        buffer = io.BytesIO()
        wb.save(buffer)
        return (
            buffer.getvalue(),
            f"progress_report_{generated_at}.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    def _generate_professional_pdf(
        self, db, user_id: str, user_name: str, generated_at: str
    ) -> Tuple[bytes, str, str]:
        """
        Professional assessment-report-style PDF: cover header, summary
        stat cards, gesture-wise performance table, an improvement-across-
        attempts line chart, weakest gestures, common feedback/mistakes,
        and personalized recommendations -- all built from the same real
        `attempts` data as `generate_assessment_report()` and the same
        `RecommendationService` used by the dashboard's "Recommended for
        You" section, so nothing here is a second, disagreeing source of
        truth.
        """
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import inch
        from reportlab.platypus import (
            HRFlowable,
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )

        report = self.generate_assessment_report(db, user_id)
        recommendations = self.recommendation_service.get_recommendations(db, user_id, top_n=5)
        report_id = f"RPT-{uuid.uuid4().hex[:10].upper()}"

        summary = report["summary"]
        styles = getSampleStyleSheet()
        brand_color = colors.HexColor("#4f46e5")
        muted_color = colors.HexColor("#64748b")
        light_bg = colors.HexColor("#eef2ff")

        title_style = ParagraphStyle(
            "ReportTitle", parent=styles["Title"], textColor=brand_color, fontSize=22, spaceAfter=2
        )
        subtitle_style = ParagraphStyle(
            "ReportSubtitle", parent=styles["Normal"], textColor=muted_color, fontSize=10
        )
        section_style = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            textColor=colors.HexColor("#1e293b"),
            spaceBefore=16,
            spaceAfter=8,
        )
        card_number_style = ParagraphStyle(
            "CardNumber", parent=styles["Normal"], fontSize=18, textColor=brand_color, alignment=1, leading=22
        )
        card_label_style = ParagraphStyle(
            "CardLabel", parent=styles["Normal"], fontSize=8, textColor=muted_color, alignment=1
        )

        elements = []

        # --- Cover / header ---
        elements.append(Paragraph("AI-Powered Sign Language Learning &amp; Assessment Platform", subtitle_style))
        elements.append(Paragraph("Assessment / Practice Report", title_style))
        elements.append(HRFlowable(width="100%", thickness=1.2, color=brand_color, spaceAfter=8))

        header_table = Table(
            [
                ["Learner", user_name, "Report ID", report_id],
                ["Date", datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"), "Total Attempts", str(summary["total_attempts"])],
            ],
            colWidths=[70, 165, 70, 165],
        )
        header_table.setStyle(
            TableStyle(
                [
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("TEXTCOLOR", (0, 0), (0, -1), muted_color),
                    ("TEXTCOLOR", (2, 0), (2, -1), muted_color),
                    ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                    ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(header_table)
        elements.append(Spacer(1, 16))

        # --- Summary stat cards ---
        elements.append(Paragraph("Summary", section_style))
        card_defs = [
            ("Total Attempts", str(summary["total_attempts"])),
            ("Correct", str(summary["correct_attempts"])),
            ("Incorrect", str(summary["incorrect_attempts"])),
            ("Overall Score", f"{summary['overall_score']:.1f}"),
            ("Avg. Confidence", f"{summary['average_confidence'] * 100:.1f}%"),
            ("Avg. Response Time", f"{summary['average_inference_latency_ms']:.0f} ms"),
            (
                "Stability Score",
                f"{summary['average_stability_score']:.1f}" if summary.get("average_stability_score") is not None else "N/A",
            ),
            (
                "Avg. Completion Time",
                f"{summary['average_gesture_completion_time_seconds']:.1f}s"
                if summary.get("average_gesture_completion_time_seconds") is not None
                else "N/A",
            ),
        ]
        elements.append(self._build_stat_cards(card_defs, card_number_style, card_label_style, light_bg))
        elements.append(Spacer(1, 10))

        # --- Gesture-wise performance ---
        elements.append(Paragraph("Gesture-Wise Performance", section_style))
        gesture_rows = sorted(report["gesture_performance"], key=lambda g: g["label"])
        gesture_data = [["Gesture", "Attempts", "Correct", "Accuracy"]] + (
            [[g["label"], str(g["attempts"]), str(g["correct"]), f"{g['accuracy']:.1f}%"] for g in gesture_rows]
            or [["No data yet", "", "", ""]]
        )
        elements.append(self._styled_table(gesture_data, brand_color, col_widths=[100, 100, 100, 100]))
        elements.append(Spacer(1, 10))

        # --- Improvement across attempts (chart) ---
        elements.append(Paragraph("Improvement Across Attempts", section_style))
        improvement = report["improvement_across_attempts"]
        chart_flowable = self._build_improvement_chart(improvement, brand_color)
        if chart_flowable is not None:
            elements.append(chart_flowable)
        else:
            elements.append(Paragraph("Not enough attempts yet to chart improvement.", styles["Normal"]))
        elements.append(Spacer(1, 10))

        # --- Weakest gestures ---
        elements.append(Paragraph("Weakest Gestures", section_style))
        weakest = report["most_difficult_gestures"]
        weak_data = [["Gesture", "Attempts", "Correct", "Accuracy"]] + (
            [[g["label"], str(g["attempts"]), str(g["correct"]), f"{g['accuracy']:.1f}%"] for g in weakest]
            or [["No data yet", "", "", ""]]
        )
        elements.append(self._styled_table(weak_data, colors.HexColor("#dc2626"), col_widths=[100, 100, 100, 100]))
        elements.append(Spacer(1, 10))

        # --- Feedback / common mistakes ---
        elements.append(Paragraph("Feedback &amp; Common Mistakes", section_style))
        mistakes = report["common_mistakes"][:8]
        if mistakes:
            mistake_data = [["Mistake (Expected -> Predicted)", "Count"]] + [
                [m["mistake"], str(m["count"])] for m in mistakes
            ]
            elements.append(self._styled_table(mistake_data, muted_color, col_widths=[330, 70]))
        else:
            elements.append(Paragraph("No recurring mistakes recorded -- great consistency!", styles["Normal"]))
        elements.append(Spacer(1, 10))

        # --- Recommendations ---
        elements.append(Paragraph("Recommended Next Practice", section_style))
        if recommendations:
            rec_data = [["Gesture", "Reason", "Accuracy"]] + [
                [
                    r["label"],
                    r["reason"],
                    f"{r['accuracy']:.1f}%" if r["accuracy"] is not None else "Not practiced",
                ]
                for r in recommendations
            ]
            elements.append(self._styled_table(rec_data, colors.HexColor("#059669"), col_widths=[80, 220, 100]))
        else:
            elements.append(Paragraph("Keep practicing to unlock personalized recommendations.", styles["Normal"]))

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            topMargin=0.6 * inch,
            bottomMargin=0.6 * inch,
            leftMargin=0.6 * inch,
            rightMargin=0.6 * inch,
        )
        doc.build(
            elements,
            onFirstPage=self._pdf_footer(report_id),
            onLaterPages=self._pdf_footer(report_id),
        )
        return buffer.getvalue(), f"assessment_report_{generated_at}.pdf", "application/pdf"

    @staticmethod
    def _pdf_footer(report_id: str):
        from reportlab.lib.pagesizes import letter

        def _draw(canvas, doc):
            canvas.saveState()
            canvas.setFont("Helvetica", 8)
            canvas.setFillColor("#94a3b8")
            canvas.drawString(0.6 * 72, 0.4 * 72, f"{report_id} - Page {doc.page}")
            canvas.drawRightString(
                letter[0] - 0.6 * 72, 0.4 * 72, "AI-Powered Sign Language Learning & Assessment Platform"
            )
            canvas.restoreState()

        return _draw

    @staticmethod
    def _styled_table(data: list, header_color, col_widths=None) -> "Table":
        from reportlab.lib import colors
        from reportlab.platypus import Table, TableStyle

        table = Table(data, hAlign="LEFT", colWidths=col_widths)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), header_color),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        return table

    @staticmethod
    def _build_stat_cards(card_defs, number_style, label_style, bg_color) -> "Table":
        """Renders a row (or two) of colored stat 'cards' using a Table of
        mini-Tables, since PDF layout has no native card/flexbox concept."""
        from reportlab.lib import colors
        from reportlab.platypus import Paragraph, Table, TableStyle

        cards = []
        for label, value in card_defs:
            mini = Table([[Paragraph(value, number_style)], [Paragraph(label, label_style)]], colWidths=[110])
            mini.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), bg_color),
                        ("BOX", (0, 0), (-1, -1), 0.75, colors.HexColor("#c7d2fe")),
                        ("TOPPADDING", (0, 0), (-1, -1), 8),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                    ]
                )
            )
            cards.append(mini)

        rows = [cards[i : i + 4] for i in range(0, len(cards), 4)]
        grid = Table(rows, colWidths=[118] * 4)
        grid.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]))
        return grid

    @staticmethod
    def _build_improvement_chart(improvement: list, line_color):
        """Simple line chart (reportlab.graphics, no extra dependency)
        showing per-attempt score progression. Returns None if there's
        not enough data to make a meaningful chart."""
        if len(improvement) < 2:
            return None

        from reportlab.graphics.charts.linecharts import HorizontalLineChart
        from reportlab.graphics.shapes import Drawing
        from reportlab.lib import colors

        # Cap to the most recent 30 attempts so the x-axis stays readable.
        points = improvement[-30:]
        scores = [p["score"] for p in points]

        drawing = Drawing(460, 160)
        chart = HorizontalLineChart()
        chart.x = 40
        chart.y = 20
        chart.width = 400
        chart.height = 120
        chart.data = [scores]
        chart.lines[0].strokeColor = line_color
        chart.lines[0].strokeWidth = 1.5
        chart.categoryAxis.categoryNames = [str(p["attempt_number"]) for p in points]
        chart.categoryAxis.labels.fontSize = 6
        chart.categoryAxis.labels.angle = 0
        # Thin out x-axis labels if there are many points.
        if len(points) > 12:
            step = max(1, len(points) // 12)
            for i, name in enumerate(chart.categoryAxis.categoryNames):
                if i % step != 0:
                    chart.categoryAxis.categoryNames[i] = ""
        chart.valueAxis.valueMin = 0
        chart.valueAxis.valueMax = 100
        chart.valueAxis.valueStep = 25
        chart.valueAxis.labels.fontSize = 7
        drawing.add(chart)
        return drawing

    @staticmethod
    def _legacy_generate_pdf(summary: dict, user_name: str, generated_at: str) -> Tuple[bytes, str, str]:
        """Preserved for backward compatibility / reference. No longer
        called by `generate()` -- see `_generate_professional_pdf()`."""
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        elements = []

        elements.append(Paragraph("ASL Learning Progress Report", styles["Title"]))
        elements.append(Paragraph(f"Learner: {user_name}", styles["Normal"]))
        elements.append(Paragraph(f"Generated: {datetime.utcnow().isoformat()}", styles["Normal"]))
        elements.append(Spacer(1, 16))

        summary_table_data = [
            ["Metric", "Value"],
            ["Total Attempts", str(summary["total_attempts"])],
            ["Overall Accuracy", f"{summary['overall_accuracy']*100:.1f}%"],
            ["Average Confidence", f"{summary['average_confidence']*100:.1f}%"],
            ["Today's Accuracy", f"{summary['todays_accuracy']*100:.1f}%"],
            ["Practice Sessions", str(summary["practice_sessions"])],
            ["Daily Streak", f"{summary['daily_streak']} day(s)"],
        ]
        summary_table = Table(summary_table_data, hAlign="LEFT")
        summary_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                ]
            )
        )
        elements.append(summary_table)
        elements.append(Spacer(1, 20))

        elements.append(Paragraph("Weakest Letters", styles["Heading2"]))
        weak_data = [["Label", "Attempts", "Correct", "Accuracy"]] + [
            [r["label"], str(r["attempts"]), str(r["correct"]), f"{r['accuracy']*100:.1f}%"]
            for r in summary["weakest_letters"]
        ] or [["No data yet", "", "", ""]]
        weak_table = Table(weak_data, hAlign="LEFT")
        weak_table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey), ("FONTSIZE", (0, 0), (-1, -1), 9)]))
        elements.append(weak_table)
        elements.append(Spacer(1, 20))

        elements.append(Paragraph("Recent Attempts", styles["Heading2"]))
        recent_data = [["Expected", "Predicted", "Confidence", "Correct", "Timestamp"]] + [
            [a["expected_label"], a["predicted_label"], f"{a['confidence']*100:.1f}%", "Yes" if a["is_correct"] else "No", a["created_at"]]
            for a in summary["recent_attempts"]
        ] or [["No attempts yet", "", "", "", ""]]
        recent_table = Table(recent_data, hAlign="LEFT")
        recent_table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey), ("FONTSIZE", (0, 0), (-1, -1), 8)]))
        elements.append(recent_table)

        doc.build(elements)
        return buffer.getvalue(), f"progress_report_{generated_at}.pdf", "application/pdf"
