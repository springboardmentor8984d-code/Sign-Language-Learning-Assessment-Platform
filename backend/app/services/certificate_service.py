import io
import uuid
import textwrap
from datetime import datetime
from sqlalchemy.orm import Session

from backend.app.models.certificate import Certificate
from backend.app.models.certificate_template import CertificateTemplate
from backend.app.models.user import User
from backend.app.models.course import Course
from backend.app.models.assessment_attempt import AssessmentAttempt

from reportlab.lib.pagesizes import letter, landscape
from reportlab.lib import colors
from reportlab.pdfgen import canvas


class CertificateService:

    @staticmethod
    def generate_cert_code() -> str:
        """Generate unique official certificate ID (e.g. SLAI-2026-A1B2C3)."""
        short_uuid = str(uuid.uuid4()).replace("-", "").upper()[:8]
        year = datetime.utcnow().year
        return f"SLAI-{year}-{short_uuid}"

    @staticmethod
    def get_cert_level(score: float, thresholds: dict = None) -> str:
        """Map assessment percentage score to formal certification level."""
        if thresholds:
            if score >= thresholds.get("PROFESSIONAL", 95):
                return "PROFESSIONAL"
            if score >= thresholds.get("ADVANCED", 90):
                return "ADVANCED"
            if score >= thresholds.get("INTERMEDIATE", 80):
                return "INTERMEDIATE"
            return "BEGINNER"
        else:
            if score >= 95:
                return "PROFESSIONAL"
            elif score >= 90:
                return "ADVANCED"
            elif score >= 80:
                return "INTERMEDIATE"
            else:
                return "BEGINNER"

    def resolve_signatories(
        self,
        db: Session,
        course: Course,
        template: CertificateTemplate = None
    ) -> tuple:
        """
        Dynamically determine trainer and administrator signatories from the database.
        Zero hardcoded names — strictly resolves according to actual assigned roles.
        """
        # 1. Trainer / Instructor
        trainer_name = None
        trainer_title = "Lead ASL Instructor"

        if template and template.trainer_name and template.trainer_name.strip():
            trainer_name = template.trainer_name.strip()
            if template.trainer_title:
                trainer_title = template.trainer_title.strip()
        elif course and course.instructor_id:
            instructor = db.query(User).filter(User.user_id == course.instructor_id).first()
            if instructor:
                trainer_name = instructor.full_name
                trainer_title = "Assigned Course Instructor"

        if not trainer_name:
            # Fallback to any instructor or accessibility trainer in DB
            trainer_user = db.query(User).filter(
                User.role.in_(["INSTRUCTOR", "ACCESSIBILITY_TRAINER"])
            ).first()
            trainer_name = trainer_user.full_name if trainer_user else "Lead ASL Trainer"

        # 2. Administrator
        admin_name = None
        admin_title = "Platform Administrator"

        if template and template.admin_name and template.admin_name.strip():
            admin_name = template.admin_name.strip()
            if template.admin_title:
                admin_title = template.admin_title.strip()
        else:
            admin_user = db.query(User).filter(User.role == "ADMIN").order_by(User.user_id.asc()).first()
            admin_name = admin_user.full_name if admin_user else "Platform Administrator"

        return trainer_name, trainer_title, admin_name, admin_title

    def issue_certificate(
        self,
        db: Session,
        user: User,
        course: Course,
        attempt: AssessmentAttempt
    ) -> Certificate:
        """
        Issue or update official certificate record in the database.
        Idempotent: prevents duplicate records if certificate already exists.
        """
        # Look for course-specific certificate template
        template = db.query(CertificateTemplate).filter(
            CertificateTemplate.course_id == course.course_id,
            CertificateTemplate.is_active == True
        ).first()

        if not template:
            template = db.query(CertificateTemplate).filter(
                CertificateTemplate.course_id == None,
                CertificateTemplate.is_active == True
            ).first()

        trainer_name, _, admin_name, _ = self.resolve_signatories(db, course, template)

        # Check if certificate already exists for this learner & course
        existing = db.query(Certificate).filter(
            Certificate.user_id == user.user_id,
            Certificate.course_id == course.course_id
        ).first()

        cert_level = self.get_cert_level(
            attempt.score_percentage,
            course.cert_level_thresholds
        )

        course_desc = (course.description or "").strip()
        if not course_desc:
            course_desc = "Master the fundamentals of American Sign Language through structured lessons and AI-assisted gesture recognition."

        if existing:
            # Update score / level / signatories if attempt score is equal or improved
            if attempt.score_percentage >= existing.score_percentage:
                existing.score_percentage = attempt.score_percentage
                existing.cert_level = cert_level
                existing.assessment_attempt_id = attempt.attempt_id
                existing.course_description = course_desc
                existing.trainer_name = trainer_name
                existing.admin_name = admin_name
                existing.completion_percentage = 100.0
                if template:
                    existing.template_id = template.template_id
                db.commit()
                db.refresh(existing)
            return existing

        # Create new certificate record
        cert_code = self.generate_cert_code()

        cert = Certificate(
            cert_code=cert_code,
            user_id=user.user_id,
            course_id=course.course_id,
            assessment_attempt_id=attempt.attempt_id,
            template_id=template.template_id if template else None,
            full_name=user.full_name,
            course_name=course.title,
            course_description=course_desc,
            score_percentage=attempt.score_percentage,
            completion_percentage=100.0,
            cert_level=cert_level,
            cert_type="COURSE_COMPLETION",
            trainer_name=trainer_name,
            admin_name=admin_name,
            issued_at=datetime.utcnow()
        )

        db.add(cert)
        db.commit()
        db.refresh(cert)
        return cert

    def generate_pdf(
        self,
        cert: Certificate,
        template: CertificateTemplate = None,
        db: Session = None
    ) -> bytes:
        """
        Generate high-resolution landscape academic certificate PDF using ReportLab.
        Contains dynamic database values for learner, course, score, date, and signatories.
        """
        buffer = io.BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=landscape(letter))
        width, height = landscape(letter)  # 792 x 612 points

        # Template fallbacks
        cert_title = template.title if (template and template.title) else "CERTIFICATE OF COMPLETION"
        cert_subtitle = template.subtitle if (template and template.subtitle) else "Sign Language Learning & Assessment Platform"
        statement_text = template.statement_text if (template and template.statement_text) else "This certificate is proudly presented to"
        footer_text = template.footer_text if (template and template.footer_text) else "SignLearn AI — Sign Language Learning & Assessment Platform"

        trainer_name = cert.trainer_name or (template.trainer_name if template else None) or "Lead ASL Instructor"
        trainer_title = (template.trainer_title if template else None) or "Trainer / Lead ASL Instructor"

        admin_name = cert.admin_name or (template.admin_name if template else None) or "Platform Administrator"
        admin_title = (template.admin_title if template else None) or "Administrator / Platform Director"

        # -------------------------------------------------------------
        # 1. Background & Decorative Borders
        # -------------------------------------------------------------
        # Subtle off-white parchment background
        pdf.setFillColor(colors.HexColor("#FCFDFE"))
        pdf.rect(0, 0, width, height, fill=True, stroke=False)

        # Outer Dark Slate/Navy Border
        pdf.setStrokeColor(colors.HexColor("#0F172A"))
        pdf.setLineWidth(4)
        pdf.rect(22, 22, width - 44, height - 44)

        # Inner Royal Blue / Gold Accent Border
        pdf.setStrokeColor(colors.HexColor("#1E40AF"))
        pdf.setLineWidth(1.5)
        pdf.rect(28, 28, width - 56, height - 56)

        # Decorative Corner Brackets
        pdf.setStrokeColor(colors.HexColor("#B45309"))
        pdf.setLineWidth(2)
        # Top-Left
        pdf.line(34, height - 34, 54, height - 34)
        pdf.line(34, height - 34, 34, height - 54)
        # Top-Right
        pdf.line(width - 34, height - 34, width - 54, height - 34)
        pdf.line(width - 34, height - 34, width - 34, height - 54)
        # Bottom-Left
        pdf.line(34, 34, 54, 34)
        pdf.line(34, 34, 34, 54)
        # Bottom-Right
        pdf.line(width - 34, 34, width - 54, 34)
        pdf.line(width - 34, 34, width - 34, 54)

        # -------------------------------------------------------------
        # 2. Header Section
        # -------------------------------------------------------------
        pdf.setFillColor(colors.HexColor("#0F172A"))
        pdf.setFont("Helvetica-Bold", 26)
        pdf.drawCentredString(width / 2.0, height - 68, "SIGNLEARN AI")

        pdf.setFillColor(colors.HexColor("#1D4ED8"))
        pdf.setFont("Helvetica-Bold", 14)
        pdf.drawCentredString(width / 2.0, height - 88, cert_title.upper())

        pdf.setFillColor(colors.HexColor("#64748B"))
        pdf.setFont("Helvetica", 9.5)
        pdf.drawCentredString(width / 2.0, height - 104, cert_subtitle)

        # Divider line
        pdf.setStrokeColor(colors.HexColor("#93C5FD"))
        pdf.setLineWidth(1)
        pdf.line(width / 2.0 - 160, height - 114, width / 2.0 + 160, height - 114)

        # -------------------------------------------------------------
        # 3. Main Certification Statement & Learner Name
        # -------------------------------------------------------------
        pdf.setFillColor(colors.HexColor("#475569"))
        pdf.setFont("Helvetica-Oblique", 11)
        pdf.drawCentredString(width / 2.0, height - 138, statement_text)

        # Recipient Name (Large, bold, prominent)
        pdf.setFillColor(colors.HexColor("#0F172A"))
        pdf.setFont("Helvetica-Bold", 24)
        pdf.drawCentredString(width / 2.0, height - 168, cert.full_name.upper())

        # Underline accent for name
        pdf.setStrokeColor(colors.HexColor("#D97706"))
        pdf.setLineWidth(1.5)
        name_width = min(pdf.stringWidth(cert.full_name.upper(), "Helvetica-Bold", 24) + 30, 400)
        pdf.line(width / 2.0 - name_width / 2.0, height - 176, width / 2.0 + name_width / 2.0, height - 176)

        # -------------------------------------------------------------
        # 4. Course Title & Description
        # -------------------------------------------------------------
        pdf.setFillColor(colors.HexColor("#475569"))
        pdf.setFont("Helvetica-Oblique", 10.5)
        pdf.drawCentredString(width / 2.0, height - 198, "for successfully completing the formal course requirements for")

        pdf.setFillColor(colors.HexColor("#1E3A8A"))
        pdf.setFont("Helvetica-Bold", 17)
        pdf.drawCentredString(width / 2.0, height - 222, cert.course_name)

        # Course Description (Wrapped clean lines)
        desc_text = cert.course_description or "Mastering the essential vocabulary, expressive grammar, and AI-validated gestures of American Sign Language."
        wrapper = textwrap.TextWrapper(width=95)
        desc_lines = wrapper.wrap(desc_text)[:2]

        pdf.setFillColor(colors.HexColor("#334155"))
        pdf.setFont("Helvetica", 9)
        cur_y = height - 240
        for line in desc_lines:
            pdf.drawCentredString(width / 2.0, cur_y, line)
            cur_y -= 12

        # -------------------------------------------------------------
        # 5. Course & Assessment Metadata Card
        # -------------------------------------------------------------
        card_y = height - 315
        card_h = 44
        card_w = width - 130
        card_x = (width - card_w) / 2.0

        pdf.setFillColor(colors.HexColor("#F8FAFC"))
        pdf.setStrokeColor(colors.HexColor("#E2E8F0"))
        pdf.setLineWidth(1)
        pdf.roundRect(card_x, card_y, card_w, card_h, 8, fill=True, stroke=True)

        col_w = card_w / 4.0
        date_str = cert.issued_at.strftime("%B %d, %Y") if cert.issued_at else datetime.utcnow().strftime("%B %d, %Y")

        # Col 1: Certification Level
        pdf.setFillColor(colors.HexColor("#64748B"))
        pdf.setFont("Helvetica-Bold", 7.5)
        pdf.drawCentredString(card_x + col_w * 0.5, card_y + 26, "CERTIFICATION LEVEL")
        pdf.setFillColor(colors.HexColor("#1D4ED8"))
        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawCentredString(card_x + col_w * 0.5, card_y + 11, cert.cert_level)

        # Col 2: Final Assessment Score
        pdf.setFillColor(colors.HexColor("#64748B"))
        pdf.setFont("Helvetica-Bold", 7.5)
        pdf.drawCentredString(card_x + col_w * 1.5, card_y + 26, "FINAL ASSESSMENT SCORE")
        pdf.setFillColor(colors.HexColor("#047857"))
        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawCentredString(card_x + col_w * 1.5, card_y + 11, f"{cert.score_percentage:.1f}%")

        # Col 3: Course Completion
        pdf.setFillColor(colors.HexColor("#64748B"))
        pdf.setFont("Helvetica-Bold", 7.5)
        pdf.drawCentredString(card_x + col_w * 2.5, card_y + 26, "COURSE COMPLETION")
        pdf.setFillColor(colors.HexColor("#0F172A"))
        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawCentredString(card_x + col_w * 2.5, card_y + 11, f"{cert.completion_percentage:.0f}%")

        # Col 4: Issue Date
        pdf.setFillColor(colors.HexColor("#64748B"))
        pdf.setFont("Helvetica-Bold", 7.5)
        pdf.drawCentredString(card_x + col_w * 3.5, card_y + 26, "ISSUE DATE")
        pdf.setFillColor(colors.HexColor("#0F172A"))
        pdf.setFont("Helvetica-Bold", 10)
        pdf.drawCentredString(card_x + col_w * 3.5, card_y + 11, date_str)

        # -------------------------------------------------------------
        # 6. Signature Area (Trainer & Administrator)
        # -------------------------------------------------------------
        sig_y = 110

        # Left Signature Line (Trainer)
        pdf.setStrokeColor(colors.HexColor("#94A3B8"))
        pdf.setLineWidth(1)
        pdf.line(75, sig_y, 275, sig_y)

        pdf.setFillColor(colors.HexColor("#64748B"))
        pdf.setFont("Helvetica-Bold", 8)
        pdf.drawString(75, sig_y - 12, "Trainer:")

        pdf.setFillColor(colors.HexColor("#0F172A"))
        pdf.setFont("Helvetica-Bold", 10.5)
        pdf.drawString(75, sig_y - 25, trainer_name)

        pdf.setFillColor(colors.HexColor("#64748B"))
        pdf.setFont("Helvetica", 8)
        pdf.drawString(75, sig_y - 37, trainer_title)

        # Right Signature Line (Administrator)
        pdf.setStrokeColor(colors.HexColor("#94A3B8"))
        pdf.setLineWidth(1)
        pdf.line(width - 275, sig_y, width - 75, sig_y)

        pdf.setFillColor(colors.HexColor("#64748B"))
        pdf.setFont("Helvetica-Bold", 8)
        pdf.drawString(width - 275, sig_y - 12, "Administrator:")

        pdf.setFillColor(colors.HexColor("#0F172A"))
        pdf.setFont("Helvetica-Bold", 10.5)
        pdf.drawString(width - 275, sig_y - 25, admin_name)

        pdf.setFillColor(colors.HexColor("#64748B"))
        pdf.setFont("Helvetica", 8)
        pdf.drawString(width - 275, sig_y - 37, admin_title)

        # Center Official Platform Seal Symbol
        pdf.setFillColor(colors.HexColor("#1E3A8A"))
        pdf.setFont("Helvetica-Bold", 9)
        pdf.drawCentredString(width / 2.0, sig_y - 15, "OFFICIAL CERTIFICATION")
        pdf.setFillColor(colors.HexColor("#D97706"))
        pdf.setFont("Helvetica", 8)
        pdf.drawCentredString(width / 2.0, sig_y - 28, "★ SIGNLEARN AI VERIFIED ★")

        # -------------------------------------------------------------
        # 7. Footer & Verification Info
        # -------------------------------------------------------------
        pdf.setFillColor(colors.HexColor("#64748B"))
        pdf.setFont("Helvetica", 8)
        pdf.drawCentredString(width / 2.0, 48, footer_text)

        pdf.setFillColor(colors.HexColor("#94A3B8"))
        pdf.setFont("Helvetica", 7.5)
        pdf.drawCentredString(
            width / 2.0,
            36,
            f"Certificate ID: {cert.cert_code}   |   Verification: Authorized SignLearn AI Engine"
        )

        pdf.showPage()
        pdf.save()
        buffer.seek(0)
        return buffer.getvalue()
