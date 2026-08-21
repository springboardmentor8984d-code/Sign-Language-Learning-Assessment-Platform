"""
certificate_pdf.py
---------------------
Sprint 8 / Phase 24-26, 44: professional PDF certificate generation.

Reuses `fpdf2` - the SAME library `report_export_service.py` already
uses (Sprint 1), not a second PDF dependency. Adds `qrcode` (new this
sprint) for the verification QR code only.

Phase 44 (file safety): filenames are generated entirely server-side
from the certificate's own UUID - never from any learner-supplied
string - and written only under a fixed, controlled directory. This
module is intentionally the ONLY place that constructs a certificate
file path, so swapping to cloud object storage later means changing
one function, not every call site (see docs/certification.md
§Certificate File Storage).

Design note: the certificate layout below is intentionally built with
absolute-position drawing (rects/lines/ellipses + set_xy) rather than
fpdf2's flowing layout helpers, so every element's placement is exact
and predictable on the fixed A4-landscape canvas. Only the FPDF core
fonts (Helvetica, Times) are used, so no font files need to be bundled
with the app.
"""

import io
from pathlib import Path

import qrcode
from fpdf import FPDF

from app.core.config import settings

_CERTIFICATES_DIR = Path(__file__).resolve().parents[3] / "reports" / "certificates"

# ---------------------------------------------------------------------------
# Palette - navy / cream / gold, matching the SignPath brand identity used
# elsewhere in the app (frontend --ink / --parchment / --amber tokens).
# ---------------------------------------------------------------------------
_NAVY = (18, 32, 58)
_NAVY_SOFT = (58, 74, 102)
_GOLD = (176, 141, 76)
_GOLD_LIGHT = (208, 178, 118)
_CREAM = (250, 247, 239)
_CREAM_LINE = (241, 234, 217)
_MUTED = (110, 106, 96)

_PAGE_W, _PAGE_H = 297, 210  # A4 landscape, in mm


def _storage_path_for(certificate_id: str) -> Path:
    """Phase 44: the ONE function that turns a certificate id into a
    filesystem path. Filename is the certificate's own UUID (server-
    generated, never user input) - collision-free and unguessable
    without already knowing the certificate id."""
    _CERTIFICATES_DIR.mkdir(parents=True, exist_ok=True)
    return _CERTIFICATES_DIR / f"{certificate_id}.pdf"


def build_verification_url(verification_code: str) -> str:
    base = settings.PUBLIC_APP_URL.rstrip("/")
    return f"{base}/verify-certificate/{verification_code}"


def _diamond(pdf: FPDF, cx: float, cy: float, r: float, color, width: float = 0.25) -> None:
    """Small rotated-square accent - the geometric motif echoed in the
    corner ornaments, the title divider and the background watermark."""
    pdf.set_draw_color(*color)
    pdf.set_line_width(width)
    pdf.line(cx - r, cy, cx, cy - r)
    pdf.line(cx, cy - r, cx + r, cy)
    pdf.line(cx + r, cy, cx, cy + r)
    pdf.line(cx, cy + r, cx - r, cy)


def _corner_ornament(pdf: FPDF, x: float, y: float, dx: int, dy: int, size: float = 9) -> None:
    """L-bracket + diamond accent at one corner of the frame. dx/dy in
    {-1, 1} mirror the bracket to point into the frame from each corner."""
    pdf.set_draw_color(*_GOLD)
    pdf.set_line_width(0.5)
    pdf.line(x, y, x + dx * size, y)
    pdf.line(x, y, x, y + dy * size)
    _diamond(pdf, x + dx * 4, y + dy * 4, 1.6, _GOLD, 0.3)


def _draw_background(pdf: FPDF) -> None:
    pdf.set_fill_color(*_CREAM)
    pdf.rect(0, 0, _PAGE_W, _PAGE_H, style="F")
    # very light geometric watermark, echoing the diamond/facet motif -
    # subtle enough to never compete with the text sitting over it
    for cx, cy, r in [(70, 100, 46), (227, 100, 46)]:
        _diamond(pdf, cx, cy, r, _CREAM_LINE, 0.3)


def _draw_header(pdf: FPDF) -> None:
    pdf.set_fill_color(*_NAVY)
    pdf.rect(0, 0, _PAGE_W, 34, style="F")
    pdf.set_fill_color(*_GOLD)
    pdf.rect(0, 34, _PAGE_W, 1.1, style="F")

    pdf.set_xy(0, 9)
    pdf.set_font("Times", "B", 20)
    pdf.set_text_color(245, 240, 228)
    pdf.cell(_PAGE_W, 9, "SignPath", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(*_GOLD_LIGHT)
    pdf.set_x(0)
    pdf.cell(_PAGE_W, 6, "S I G N   L A N G U A G E   L E A R N I N G   &   A S S E S S M E N T", align="C")


def _draw_frame(pdf: FPDF) -> None:
    pdf.set_draw_color(*_GOLD)
    pdf.set_line_width(0.6)
    pdf.rect(9, 42, _PAGE_W - 18, 160)
    pdf.set_draw_color(*_GOLD_LIGHT)
    pdf.set_line_width(0.25)
    pdf.rect(12, 45, _PAGE_W - 24, 154)

    fx0, fy0, fx1, fy1 = 9, 42, _PAGE_W - 9, 202
    _corner_ornament(pdf, fx0, fy0, 1, 1)
    _corner_ornament(pdf, fx1, fy0, -1, 1)
    _corner_ornament(pdf, fx0, fy1, 1, -1)
    _corner_ornament(pdf, fx1, fy1, -1, -1)


def _draw_score_badge(pdf: FPDF, performance_score: float) -> None:
    bcx, bcy, br = _PAGE_W / 2, 150, 14
    pdf.set_fill_color(*_CREAM)
    pdf.set_draw_color(*_GOLD)
    pdf.set_line_width(0.6)
    pdf.ellipse(bcx - br, bcy - br, br * 2, br * 2, style="DF")
    pdf.set_draw_color(*_GOLD_LIGHT)
    pdf.set_line_width(0.25)
    pdf.ellipse(bcx - br + 2, bcy - br + 2, (br - 2) * 2, (br - 2) * 2, style="D")

    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(*_GOLD)
    pdf.set_xy(bcx - 30, bcy - br - 7)
    pdf.cell(60, 5, "O V E R A L L   S C O R E", align="C")

    pdf.set_font("Times", "B", 17)
    pdf.set_text_color(*_NAVY)
    pdf.set_xy(bcx - 20, bcy - 7)
    pdf.cell(40, 9, f"{performance_score:.0f}", align="C")
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(*_MUTED)
    pdf.set_xy(bcx - 20, bcy + 3)
    pdf.cell(40, 5, "out of 100", align="C")


def _draw_footer(pdf: FPDF, certificate_number: str, issued_at, verification_url: str, qr_buffer: io.BytesIO) -> None:
    pdf.set_draw_color(*_GOLD_LIGHT)
    pdf.set_line_width(0.3)
    pdf.line(20, 172, _PAGE_W - 20, 172)

    # left: certificate number + issue date
    pdf.set_xy(20, 177)
    pdf.set_font("Helvetica", "B", 8)
    pdf.set_text_color(*_GOLD)
    pdf.cell(0, 4.5, "C E R T I F I C A T E   N O .", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(20)
    pdf.set_font("Helvetica", "B", 10.5)
    pdf.set_text_color(*_NAVY)
    pdf.cell(0, 5.5, certificate_number, new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(20)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(*_MUTED)
    pdf.cell(0, 5, f"Issued on {issued_at.strftime('%B %d, %Y')}")

    # center: wordmark
    pdf.set_xy(0, 186)
    pdf.set_font("Times", "I", 10)
    pdf.set_text_color(*_NAVY_SOFT)
    pdf.cell(_PAGE_W, 5, "SignPath - Learn ASL", align="C")

    # right: QR + "Scan to Verify" - the QR still encodes the exact same
    # verification_url produced by build_verification_url(); nothing about
    # what it points to has changed, only its visual presentation.
    qr_x, qr_y, qr_s = _PAGE_W - 44, 176, 19
    pdf.image(qr_buffer, x=qr_x, y=qr_y, w=qr_s, h=qr_s)
    pdf.set_font("Helvetica", "B", 7)
    pdf.set_text_color(*_GOLD)
    pdf.set_xy(qr_x - 9, qr_y + qr_s + 1.5)
    pdf.cell(qr_s + 18, 4, "SCAN TO VERIFY", align="C")


def generate_certificate_pdf(
    *, certificate_id: str, certificate_number: str, verification_code: str,
    learner_name: str, course_title: str, issued_at, performance_score: float | None,
) -> Path:
    """
    Builds and writes the certificate PDF, returns the path it was
    written to. Contains only what Phase 24 explicitly allows - no
    password, no email, no internal database IDs, no JWT/token data.
    """
    verification_url = build_verification_url(verification_code)

    qr_img = qrcode.make(verification_url)
    qr_buffer = io.BytesIO()
    qr_img.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)

    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=False)
    pdf.add_page()

    _draw_background(pdf)
    _draw_header(pdf)
    _draw_frame(pdf)

    # title
    pdf.set_xy(0, 55)
    pdf.set_font("Times", "B", 30)
    pdf.set_text_color(*_NAVY)
    pdf.cell(_PAGE_W, 14, "Certificate of Completion", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_draw_color(*_GOLD)
    pdf.set_line_width(0.5)
    pdf.line(_PAGE_W / 2 - 22, 71, _PAGE_W / 2 + 22, 71)
    _diamond(pdf, _PAGE_W / 2, 71, 1.8, _GOLD, 0.4)

    # "this certifies that"
    pdf.set_xy(0, 78)
    pdf.set_font("Helvetica", "I", 11.5)
    pdf.set_text_color(*_MUTED)
    pdf.cell(_PAGE_W, 7, "This certifies that", align="C", new_x="LMARGIN", new_y="NEXT")

    # learner name + underline sized to the actual text width - name is
    # rendered exactly as passed in, dynamically, from the logged-in user
    pdf.set_font("Times", "B", 27)
    pdf.set_text_color(*_NAVY)
    name_w = pdf.get_string_width(learner_name)
    pdf.set_xy(0, 87)
    pdf.cell(_PAGE_W, 14, learner_name, align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(*_GOLD)
    pdf.set_line_width(0.45)
    pdf.line(_PAGE_W / 2 - name_w / 2 - 3, 102, _PAGE_W / 2 + name_w / 2 + 3, 102)

    # achievement block - course title stays dynamic, same data as before
    pdf.set_xy(0, 108)
    pdf.set_font("Helvetica", "", 11.5)
    pdf.set_text_color(*_NAVY_SOFT)
    pdf.cell(_PAGE_W, 6.5, "has successfully completed the course", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_x(0)
    pdf.set_font("Times", "B", 15)
    pdf.set_text_color(*_NAVY)
    pdf.cell(_PAGE_W, 8, course_title, align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_x(0)
    pdf.set_font("Helvetica", "", 10.5)
    pdf.set_text_color(*_MUTED)
    pdf.cell(_PAGE_W, 6, "and satisfied the required formal assessment criteria on the SignPath platform.",
              align="C", new_x="LMARGIN", new_y="NEXT")

    if performance_score is not None:
        _draw_score_badge(pdf, performance_score)

    _draw_footer(pdf, certificate_number, issued_at, verification_url, qr_buffer)

    path = _storage_path_for(certificate_id)
    pdf.output(str(path))
    return path


def read_certificate_pdf(certificate_id: str) -> bytes | None:
    """Phase 31/44: the only read path - takes a trusted, server-known
    certificate_id (never a raw path from a URL parameter)."""
    path = _storage_path_for(certificate_id)
    if not path.exists():
        return None
    return path.read_bytes()