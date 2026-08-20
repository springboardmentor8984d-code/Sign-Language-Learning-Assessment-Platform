"""
Report Export Service.
Generates dynamic PDF and Excel performance and session reports
using actual stored database attempt and session records.
"""

import io
from typing import Dict, List, Any
from datetime import datetime

import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


class ReportExportService:

    def generate_pdf_report(self, student_name: str, report_data: Dict[str, Any]) -> bytes:
        """
        Generates a clean PDF performance report byte stream.
        """
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'ReportTitle',
            parent=styles['Heading1'],
            fontSize=22,
            leading=26,
            textColor=colors.HexColor('#1E293B'),
            alignment=0,
            spaceAfter=12
        )
        subtitle_style = ParagraphStyle(
            'ReportSubtitle',
            parent=styles['Normal'],
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#64748B'),
            spaceAfter=20
        )
        section_heading = ParagraphStyle(
            'SectionHeading',
            parent=styles['Heading2'],
            fontSize=14,
            leading=18,
            textColor=colors.HexColor('#0F172A'),
            spaceBefore=14,
            spaceAfter=8
        )
        body_style = ParagraphStyle(
            'ReportBody',
            parent=styles['Normal'],
            fontSize=10,
            leading=14,
            textColor=colors.HexColor('#334155')
        )

        story = []

        # Title Block
        story.append(Paragraph("SignLearn AI — Learner Performance Report", title_style))
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
        story.append(Paragraph(f"Student: <b>{student_name}</b> | Generated: {now_str}", subtitle_style))
        story.append(Spacer(1, 10))

        # Overall Metrics Summary Table
        story.append(Paragraph("Performance Summary", section_heading))
        summary_data = [
            ["Metric", "Value"],
            ["Total Practice Attempts", str(report_data.get("total_attempts", 0))],
            ["Correct Attempts", str(report_data.get("correct", 0))],
            ["Incorrect Attempts", str(report_data.get("incorrect", 0))],
            ["Overall Accuracy", f"{report_data.get('accuracy', 0.0)}%"],
            ["Average Confidence", f"{report_data.get('average_confidence', 0.0) * 100:.1f}%"],
            ["Average Inference Time", f"{report_data.get('average_inference_time_ms', 0.0)} ms"],
        ]

        t_summary = Table(summary_data, colWidths=[240, 240])
        t_summary.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (1, 0), colors.HexColor('#4F46E5')),
            ('TEXTCOLOR', (0, 0), (1, 0), colors.white),
            ('FONTNAME', (0, 0), (1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#F8FAFC')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        story.append(t_summary)
        story.append(Spacer(1, 16))

        # Alphabet Performance Table
        story.append(Paragraph("Alphabet Breakdown", section_heading))
        alpha_perf = report_data.get("alphabet_performance", {})
        if alpha_perf:
            table_rows = [["Alphabet", "Attempts", "Correct", "Incorrect", "Accuracy %"]]
            for alpha, info in sorted(alpha_perf.items()):
                attempts_cnt = info.get("attempts", 0)
                corr_cnt = info.get("correct", 0)
                inc_cnt = info.get("incorrect", 0)
                acc_val = info.get("accuracy", 0.0)
                table_rows.append([alpha, str(attempts_cnt), str(corr_cnt), str(inc_cnt), f"{acc_val}%"])

            t_alpha = Table(table_rows, colWidths=[80, 100, 100, 100, 100])
            t_alpha.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#334155')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F1F5F9')]),
            ]))
            story.append(t_alpha)
        else:
            story.append(Paragraph("No alphabet attempts recorded yet.", body_style))

        story.append(Spacer(1, 16))

        # Session History Table
        sessions_hist = report_data.get("session_history", [])
        if sessions_hist:
            story.append(Paragraph("Session History", section_heading))
            sess_rows = [["Session ID", "Date / Start Time", "Attempts", "Correct", "Accuracy %"]]
            for s in sessions_hist:
                s_id = str(s.get("session_id", ""))
                s_time = s.get("start_time", "").replace("T", " ")[:16]
                s_att = str(s.get("attempts", 0))
                s_corr = str(s.get("correct", 0))
                s_acc = f"{s.get('accuracy', 0.0)}%"
                sess_rows.append([s_id, s_time, s_att, s_corr, s_acc])

            t_sess = Table(sess_rows, colWidths=[80, 160, 80, 80, 80])
            t_sess.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0F172A')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#F8FAFC')]),
            ]))
            story.append(t_sess)

        doc.build(story)
        buffer.seek(0)
        return buffer.getvalue()

    def generate_excel_report(self, student_name: str, report_data: Dict[str, Any]) -> bytes:
        """
        Generates a multi-sheet Excel performance report (.xlsx) byte stream:
        1. Learner Summary
        2. Alphabet Performance
        3. Session History
        4. Attempt History
        """
        wb = openpyxl.Workbook()

        title_font = Font(name="Calibri", size=16, bold=True, color="1E293B")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        header_fill = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
        dark_fill = PatternFill(start_color="334155", end_color="334155", fill_type="solid")
        border_thin = Border(
            left=Side(style='thin', color='E2E8F0'),
            right=Side(style='thin', color='E2E8F0'),
            top=Side(style='thin', color='E2E8F0'),
            bottom=Side(style='thin', color='E2E8F0')
        )

        # ----------------------------------------------------
        # Sheet 1: Learner Summary
        # ----------------------------------------------------
        ws1 = wb.active
        ws1.title = "Learner Summary"

        ws1.cell(row=1, column=1, value="SignLearn AI — Learner Performance Report").font = title_font
        ws1.cell(row=2, column=1, value=f"Student: {student_name} | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")

        ws1.cell(row=4, column=1, value="Metric").font = header_font
        ws1.cell(row=4, column=1).fill = header_fill
        ws1.cell(row=4, column=2, value="Value").font = header_font
        ws1.cell(row=4, column=2).fill = header_fill

        metrics = [
            ("Student Name", student_name),
            ("Total Practice Attempts", report_data.get("total_attempts", 0)),
            ("Correct Attempts", report_data.get("correct", 0)),
            ("Incorrect Attempts", report_data.get("incorrect", 0)),
            ("Overall Accuracy (%)", report_data.get("accuracy", 0.0)),
            ("Average Confidence", report_data.get("average_confidence", 0.0)),
            ("Average Inference Time (ms)", report_data.get("average_inference_time_ms", 0.0)),
        ]

        curr_row = 5
        for m_name, m_val in metrics:
            ws1.cell(row=curr_row, column=1, value=m_name).border = border_thin
            ws1.cell(row=curr_row, column=2, value=m_val).border = border_thin
            curr_row += 1

        # ----------------------------------------------------
        # Sheet 2: Alphabet Performance
        # ----------------------------------------------------
        ws2 = wb.create_sheet(title="Alphabet Performance")
        ws2.cell(row=1, column=1, value=f"Alphabet Performance Breakdown - {student_name}").font = title_font

        alpha_headers = ["Alphabet", "Attempts", "Correct", "Incorrect", "Accuracy (%)", "Avg Confidence"]
        for col_idx, h_text in enumerate(alpha_headers, start=1):
            cell = ws2.cell(row=3, column=col_idx, value=h_text)
            cell.font = header_font
            cell.fill = dark_fill

        curr_row = 4
        alpha_perf = report_data.get("alphabet_performance", {})
        for alpha, info in sorted(alpha_perf.items()):
            ws2.cell(row=curr_row, column=1, value=alpha).border = border_thin
            ws2.cell(row=curr_row, column=2, value=info.get("attempts", 0)).border = border_thin
            ws2.cell(row=curr_row, column=3, value=info.get("correct", 0)).border = border_thin
            ws2.cell(row=curr_row, column=4, value=info.get("incorrect", 0)).border = border_thin
            ws2.cell(row=curr_row, column=5, value=info.get("accuracy", 0.0)).border = border_thin
            ws2.cell(row=curr_row, column=6, value=info.get("average_confidence", 0.0)).border = border_thin
            curr_row += 1

        # ----------------------------------------------------
        # Sheet 3: Session History
        # ----------------------------------------------------
        ws3 = wb.create_sheet(title="Session History")
        ws3.cell(row=1, column=1, value=f"Practice Session History - {student_name}").font = title_font

        sess_headers = ["Session ID", "Start Time", "End Time", "Duration (s)", "Status", "Attempts", "Correct", "Incorrect", "Accuracy (%)"]
        for col_idx, h_text in enumerate(sess_headers, start=1):
            cell = ws3.cell(row=3, column=col_idx, value=h_text)
            cell.font = header_font
            cell.fill = header_fill

        curr_row = 4
        sessions_hist = report_data.get("session_history", [])
        for s in sessions_hist:
            ws3.cell(row=curr_row, column=1, value=s.get("session_id")).border = border_thin
            ws3.cell(row=curr_row, column=2, value=s.get("start_time", "").replace("T", " ")[:19]).border = border_thin
            ws3.cell(row=curr_row, column=3, value=s.get("end_time", "").replace("T", " ")[:19]).border = border_thin
            ws3.cell(row=curr_row, column=4, value=s.get("duration_seconds", 0)).border = border_thin
            ws3.cell(row=curr_row, column=5, value=s.get("status", "")).border = border_thin
            ws3.cell(row=curr_row, column=6, value=s.get("attempts", 0)).border = border_thin
            ws3.cell(row=curr_row, column=7, value=s.get("correct", 0)).border = border_thin
            ws3.cell(row=curr_row, column=8, value=s.get("incorrect", 0)).border = border_thin
            ws3.cell(row=curr_row, column=9, value=s.get("accuracy", 0.0)).border = border_thin
            curr_row += 1

        # ----------------------------------------------------
        # Sheet 4: Attempt History
        # ----------------------------------------------------
        ws4 = wb.create_sheet(title="Attempt History")
        ws4.cell(row=1, column=1, value=f"Persisted Practice Attempt Records - {student_name}").font = title_font

        att_headers = ["Attempt ID", "Session ID", "Expected Sign", "Predicted Sign", "Is Correct", "Confidence", "Processing Time (ms)", "Timestamp"]
        for col_idx, h_text in enumerate(att_headers, start=1):
            cell = ws4.cell(row=3, column=col_idx, value=h_text)
            cell.font = header_font
            cell.fill = dark_fill

        curr_row = 4
        attempts_hist = report_data.get("attempt_history", [])
        for a in attempts_hist:
            ws4.cell(row=curr_row, column=1, value=a.get("attempt_id")).border = border_thin
            ws4.cell(row=curr_row, column=2, value=a.get("session_id")).border = border_thin
            ws4.cell(row=curr_row, column=3, value=a.get("expected_sign")).border = border_thin
            ws4.cell(row=curr_row, column=4, value=a.get("predicted_sign")).border = border_thin
            ws4.cell(row=curr_row, column=5, value="Yes" if a.get("correct") else "No").border = border_thin
            ws4.cell(row=curr_row, column=6, value=a.get("confidence", 0.0)).border = border_thin
            ws4.cell(row=curr_row, column=7, value=a.get("processing_time_ms", 0.0)).border = border_thin
            ws4.cell(row=curr_row, column=8, value=a.get("created_at", "").replace("T", " ")[:19]).border = border_thin
            curr_row += 1

        # Auto-fit columns across all sheets
        for sheet in [ws1, ws2, ws3, ws4]:
            for col in sheet.columns:
                max_len = max(len(str(cell.value or '')) for cell in col)
                col_letter = openpyxl.utils.get_column_letter(col[0].column)
                sheet.column_dimensions[col_letter].width = max(max_len + 4, 12)

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer.getvalue()
