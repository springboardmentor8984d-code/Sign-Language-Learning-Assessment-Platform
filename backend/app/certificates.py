"""
backend/app/certificates.py

Generates a real PDF certificate file on disk when a user completes a
course (every item practiced correctly at least once - checked by the
caller before this runs). Not a placeholder image, not a template with
fake data - real name, real course, real date, real unique ID baked
into an actual PDF.
"""

from pathlib import Path
from datetime import datetime

from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas

PROJECT_ROOT = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform2")
CERTIFICATES_DIR = PROJECT_ROOT / "certificates"
CERTIFICATES_DIR.mkdir(parents=True, exist_ok=True)

COURSE_DISPLAY_NAMES = {
    "asl_alphabet": "ASL Alphabet",
    "wlasl_words": "WLASL Word Signs",
}


def generate_certificate_pdf(username: str, course_key: str, certificate_uid: str, issued_at: datetime) -> Path:
    course_name = COURSE_DISPLAY_NAMES.get(course_key, course_key)
    out_path = CERTIFICATES_DIR / f"{certificate_uid}.pdf"

    page_size = landscape(letter)
    c = canvas.Canvas(str(out_path), pagesize=page_size)
    width, height = page_size

    # Border
    c.setStrokeColor(HexColor("#2563eb"))
    c.setLineWidth(4)
    c.rect(0.4 * inch, 0.4 * inch, width - 0.8 * inch, height - 0.8 * inch)

    c.setStrokeColor(HexColor("#93c5fd"))
    c.setLineWidth(1)
    c.rect(0.55 * inch, 0.55 * inch, width - 1.1 * inch, height - 1.1 * inch)

    # Title
    c.setFillColor(HexColor("#1e3a8a"))
    c.setFont("Helvetica-Bold", 30)
    c.drawCentredString(width / 2, height - 1.6 * inch, "Certificate of Completion")

    c.setFont("Helvetica", 14)
    c.setFillColor(HexColor("#374151"))
    c.drawCentredString(width / 2, height - 2.2 * inch, "This certifies that")

    c.setFont("Helvetica-Bold", 26)
    c.setFillColor(HexColor("#111827"))
    c.drawCentredString(width / 2, height - 2.9 * inch, username)

    c.setFont("Helvetica", 14)
    c.setFillColor(HexColor("#374151"))
    c.drawCentredString(width / 2, height - 3.5 * inch, "has successfully completed the course")

    c.setFont("Helvetica-Bold", 20)
    c.setFillColor(HexColor("#2563eb"))
    c.drawCentredString(width / 2, height - 4.1 * inch, course_name)

    c.setFont("Helvetica", 11)
    c.setFillColor(HexColor("#6b7280"))
    c.drawCentredString(width / 2, height - 4.7 * inch, f"Issued {issued_at.strftime('%B %d, %Y')}")
    c.drawCentredString(width / 2, height - 5.0 * inch, f"Certificate ID: {certificate_uid}")

    c.showPage()
    c.save()
    return out_path
