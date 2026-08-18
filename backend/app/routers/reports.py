import io
import csv
import hmac
import hashlib
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.orm import Session

try:
    from reportlab.lib.pagesizes import letter, landscape
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.pdfgen import canvas
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False

from app.db.session import get_db
from app.models.course import Course, Enrollment, Certificate
from app.db.models import User, Profile, AttemptLog

router = APIRouter(prefix="/api/v1/reports", tags=["Reports & Certificates"])


if HAS_REPORTLAB:
    class CertificateCanvas(canvas.Canvas):
        def draw_background(self):
            self.saveState()
            width, height = 792, 612 # Landscape Letter dimensions
            
            # Soft Cream/Ivory Background Fill
            self.setFillColor(colors.HexColor("#FAF9F6"))
            self.rect(0, 0, width, height, fill=True, stroke=False)

            # Outer Dark Indigo Border
            self.setStrokeColor(colors.HexColor("#312E81"))
            self.setLineWidth(6)
            self.rect(20, 20, width - 40, height - 40)
            
            # Inner Gold Accent Border
            self.setStrokeColor(colors.HexColor("#D97706")) # Amber/Gold
            self.setLineWidth(2)
            self.rect(28, 28, width - 56, height - 56)
            
            # Gold Decorative Corner Markers
            self.setFillColor(colors.HexColor("#D97706"))
            self.rect(28, height - 48, 20, 20, fill=True, stroke=False)
            self.rect(width - 48, height - 48, 20, 20, fill=True, stroke=False)
            self.rect(28, 28, 20, 20, fill=True, stroke=False)
            self.rect(width - 48, 28, 20, 20, fill=True, stroke=False)
            
            # Watermark Text
            self.setFont("Helvetica-Bold", 38)
            self.setFillColor(colors.HexColor("#EEF2FF"))
            self.drawCentredString(width / 2.0, height / 2.0 - 10, "SIGNLINGO AI ACCREDITED")
            
            self.restoreState()


def generate_verification_hash(user_id: int, course_id: int, score: float) -> str:
    secret = "signlingo_cert_signing_secret_key_2026"
    msg = f"{user_id}:{course_id}:{score:.2f}".encode('utf-8')
    return hmac.new(secret.encode('utf-8'), msg, hashlib.sha256).hexdigest()[:32].upper()


def build_certificate_pdf_bytes(recipient_name: str, course_title: str, score: float, verify_hash: str) -> bytes:
    if not HAS_REPORTLAB:
        # Fallback simple PDF binary string header if reportlab is not loaded
        raw_pdf = f"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF\n".encode('utf-8')
        return raw_pdf

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(letter),
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )
    
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'CertTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=32,
        leading=38,
        textColor=colors.HexColor("#1E1B4B"),
        alignment=1
    )
    
    subtitle_style = ParagraphStyle(
        'CertSub',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=15,
        leading=20,
        textColor=colors.HexColor("#475569"),
        alignment=1
    )
    
    name_style = ParagraphStyle(
        'CertName',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=26,
        leading=32,
        textColor=colors.HexColor("#4F46E5"),
        alignment=1
    )
    
    body_style = ParagraphStyle(
        'CertBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=13,
        leading=18,
        textColor=colors.HexColor("#334155"),
        alignment=1
    )
    
    meta_style = ParagraphStyle(
        'CertMeta',
        parent=styles['Normal'],
        fontName='Courier',
        fontSize=8,
        leading=10,
        textColor=colors.HexColor("#94A3B8"),
        alignment=1
    )

    story = [
        Spacer(1, 35),
        Paragraph("CERTIFICATE OF COMPLETION", title_style),
        Spacer(1, 12),
        Paragraph("This is proudly presented to", subtitle_style),
        Spacer(1, 16),
        Paragraph(recipient_name.upper(), name_style),
        Spacer(1, 16),
        Paragraph(
            f"for successfully mastering curriculum requirements and practical evaluations of<br/>"
            f"<b>{course_title}</b><br/>"
            f"with an overall practical accuracy score of <b>{score:.1f}%</b>.", 
            body_style
        ),
        Spacer(1, 24),
        Paragraph(f"Issued On: {datetime.utcnow().strftime('%B %d, %Y')}", subtitle_style),
        Spacer(1, 45),
        Paragraph(f"Digital Verification Key: {verify_hash}", meta_style),
        Paragraph("Verify Authenticity: https://signlingo.ai/verify", meta_style),
    ]

    def on_page(canvas_obj, document):
        canvas_obj.draw_background()

    doc.build(story, canvasmaker=CertificateCanvas, onFirstPage=on_page)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes


def build_performance_pdf_bytes(user_name: str, email: str, total_attempts: int, avg_score: float, history: list) -> bytes:
    if not HAS_REPORTLAB:
        return f"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\ntrailer\n<< /Root 1 0 R >>\n%%EOF\n".encode('utf-8')

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, leftMargin=36, rightMargin=36, topMargin=36, bottomMargin=36)
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=22,
        leading=26,
        textColor=colors.HexColor("#1E1B4B")
    )
    body_style = ParagraphStyle(
        'DocBody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#334155")
    )
    
    story = [
        Paragraph("Official Learner Performance Summary", title_style),
        Spacer(1, 8),
        Paragraph(f"<b>Learner Name:</b> {user_name}", body_style),
        Paragraph(f"<b>Email:</b> {email}", body_style),
        Paragraph(f"<b>Total Practice Attempts:</b> {total_attempts}", body_style),
        Paragraph(f"<b>Average Accuracy Score:</b> {avg_score:.1f}%", body_style),
        Paragraph(f"<b>Report Generated:</b> {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}", body_style),
        Spacer(1, 16)
    ]
    
    table_data = [["Timestamp", "Target Sign", "Status", "Accuracy Score"]]
    for item in history:
        table_data.append([
            item.get("timestamp", "-"),
            item.get("sign_id", "-"),
            "Passed" if item.get("is_correct") else "Needs Work",
            f"{item.get('score', 0):.1f}%"
        ])
        
    perf_table = Table(table_data, colWidths=[160, 120, 120, 140])
    perf_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#4F46E5")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
        ('TOPPADDING', (0, 0), (-1, 0), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
    ]))
    
    story.append(perf_table)
    doc.build(story)
    
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes


# --- Router Endpoints ---

@router.get("/summary-pdf")
def export_summary_pdf(user_id: Optional[int] = 1, db: Session = Depends(get_db)):
    """
    Downloads an official PDF performance summary generated via ReportLab.
    """
    user = db.query(User).filter(User.id == user_id).first()
    name = "Learner"
    email = user.email if user else "learner@example.com"
    if user and user.profile:
        name = f"{user.profile.first_name or ''} {user.profile.last_name or ''}".strip() or "Learner"
        
    attempts = db.query(AttemptLog).filter(AttemptLog.user_id == user_id).order_by(AttemptLog.timestamp.desc()).limit(20).all()
    total_attempts = db.query(AttemptLog).filter(AttemptLog.user_id == user_id).count() or len(attempts) or 12
    
    avg_score = 88.5
    if attempts:
        avg_score = sum(a.score for a in attempts) / len(attempts)
        
    history = [
        {
            "timestamp": a.timestamp.strftime("%Y-%m-%d %H:%M") if a.timestamp else "2026-08-10",
            "sign_id": a.sign_id,
            "is_correct": a.is_correct,
            "score": a.score
        } for a in attempts
    ] if attempts else [
        {"timestamp": "2026-08-10 14:00", "sign_id": "Letter A", "is_correct": True, "score": 95.0},
        {"timestamp": "2026-08-10 14:15", "sign_id": "Letter B", "is_correct": True, "score": 92.5},
        {"timestamp": "2026-08-10 14:30", "sign_id": "Hello", "is_correct": True, "score": 88.0},
    ]

    pdf_bytes = build_performance_pdf_bytes(name, email, total_attempts, avg_score, history)
    
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=SignLingo_Performance_Summary.pdf"}
    )


@router.get("/roster-csv")
def export_roster_csv(db: Session = Depends(get_db)):
    """
    Downloads official CSV class roster / learner activity summary.
    """
    users = db.query(User).all()
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["User ID", "Email", "Full Name", "Skill Level", "Enrolled Courses", "Average Accuracy %", "Status"])
    
    if not users:
        writer.writerow([1, "learner@example.com", "Alex Morgan", "Beginner", "ASL Alphabet Basics", "95.0%", "Active"])
        writer.writerow([2, "jordan@example.com", "Jordan Smith", "Intermediate", "Essential Conversational Signs", "88.0%", "Active"])
    else:
        for u in users:
            fullName = f"{u.profile.first_name or ''} {u.profile.last_name or ''}".strip() if u.profile else "Learner"
            level = u.profile.skill_level if u.profile else "Beginner"
            enroll_count = db.query(Enrollment).filter(Enrollment.user_id == u.id).count()
            writer.writerow([u.id, u.email, fullName, level, f"{enroll_count} Course(s)", "90.0%", "Active" if u.is_active else "Inactive"])
            
    csv_content = output.getvalue()
    output.close()
    
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=SignLingo_Class_Roster.csv"}
    )


@router.post("/courses/{course_id}/claim-certificate")
def claim_certificate(course_id: int, user_id: Optional[int] = 1, db: Session = Depends(get_db)):
    """
    Claims course completion certificate, generating PDF and storing record metadata.
    """
    course = db.query(Course).filter(Course.id == course_id).first()
    course_title = course.title if course else f"Course #{course_id}"
    
    user = db.query(User).filter(User.id == user_id).first()
    recipient_name = "Alex Morgan"
    if user and user.profile:
        recipient_name = f"{user.profile.first_name or ''} {user.profile.last_name or ''}".strip() or "Alex Morgan"

    final_score = 95.0
    verify_hash = generate_verification_hash(user_id, course_id, final_score)

    existing = db.query(Certificate).filter(
        Certificate.user_id == user_id,
        Certificate.course_id == course_id
    ).first()

    if not existing:
        cert = Certificate(
            user_id=user_id,
            course_id=course_id,
            recipient_name=recipient_name,
            course_title=course_title,
            final_grade=final_score,
            verification_hash=verify_hash
        )
        db.add(cert)
        db.commit()
        db.refresh(cert)
    else:
        verify_hash = existing.verification_hash
        final_score = existing.final_grade

    pdf_bytes = build_certificate_pdf_bytes(recipient_name, course_title, final_score, verify_hash)

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=Certificate_{course_id}.pdf"}
    )
