"""
certification_service.py
----------------------------
Sprint 8 / Phase 17-23, 27-30, 42-43: certification eligibility,
issuance, public verification, and revocation.

Eligibility is ALWAYS recomputed server-side at issuance time (Phase
17-18, 42) - never trusts a client's earlier eligibility check or a
cached result. Reuses Sprint 6's SRS performance score via
`AnalyticsService` unchanged (Phase 18 - no second scoring formula).
"""

from datetime import datetime, timezone

from app.analytics.constants import PERFORMANCE_WEIGHTS  # unused directly - imported to fail loudly if Sprint 6's module ever moves
from app.core.security import generate_certificate_number, generate_verification_code
from app.repositories.assessment_attempt_repository import AssessmentAttemptRepository
from app.repositories.assessment_definition_repository import AssessmentDefinitionRepository
from app.repositories.certificate_repository import CertificateRepository
from app.services.certificate_pdf import generate_certificate_pdf
from app.services.learning_path_service import LearningPathService

# Phase 17: HEURISTIC minimum overall SRS score, centralized here (not
# scattered inline) - documented in docs/certification.md §Eligibility.
MINIMUM_PERFORMANCE_SCORE = 50.0
_CERT_NUMBER_MAX_RETRIES = 5
_VERIFICATION_CODE_MAX_RETRIES = 5


class CertificationError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


class CertificationService:
    def __init__(self, db):
        self.db = db
        self.definition_repo = AssessmentDefinitionRepository(db)
        self.attempt_repo = AssessmentAttemptRepository(db)
        self.certificate_repo = CertificateRepository(db)
        self.learning_path_service = LearningPathService(db)

    # ------------------------------------------------------------------
    # Phase 17: eligibility
    # ------------------------------------------------------------------

    def _final_assessments_for_course(self, course_id: str) -> list:
        definitions = self.definition_repo.list_for_course(course_id, active_only=True)
        return [d for d in definitions if d.assessment_type == "final_course_assessment"]

    def check_eligibility(self, user_id: str, course_id: str) -> dict:
        progress = self.learning_path_service.get_course_progress(user_id, course_id)
        course_completed = progress["total_count"] > 0 and progress["completed_count"] >= progress["total_count"]

        # A course may (temporarily, e.g. mid-versioning per Phase 38) have
        # more than one active final assessment definition - a passing
        # attempt against ANY of them satisfies the requirement, not just
        # whichever definition happens to be most recently created.
        definitions = self._final_assessments_for_course(course_id)
        assessment_passed = False
        passing_attempt = None
        matched_definition = None
        for definition in definitions:
            attempt = self.attempt_repo.get_passing_attempt(user_id, definition.id)
            if attempt is not None:
                assessment_passed = True
                passing_attempt = attempt
                matched_definition = definition
                break
        if matched_definition is None and definitions:
            matched_definition = definitions[0]  # for messaging/assessment_id purposes only

        # Phase 18: the ONE call into Sprint 6's engine - no reimplementation.
        from app.services.analytics_service import AnalyticsService
        performance = AnalyticsService(self.db).get_performance_score(user_id)
        performance_requirement_met = performance["overall_score"] >= MINIMUM_PERFORMANCE_SCORE

        requirements = {
            "course_completed": course_completed,
            "assessment_passed": assessment_passed,
            "performance_requirement_met": performance_requirement_met,
        }
        missing = []
        if not course_completed:
            missing.append("Complete all lessons in this course.")
        if matched_definition is None:
            missing.append("This course does not yet have an active final assessment configured.")
        elif not assessment_passed:
            missing.append("Pass the final course assessment.")
        if not performance_requirement_met:
            missing.append(f"Reach a minimum overall performance score of {MINIMUM_PERFORMANCE_SCORE:.0f}/100.")

        eligible = course_completed and assessment_passed and performance_requirement_met

        return {
            "eligible": eligible, "requirements": requirements, "missing": missing,
            "assessment_id": matched_definition.id if matched_definition else None,
            "passing_attempt_id": passing_attempt.id if passing_attempt else None,
            "performance_score": performance["overall_score"],
        }

    # ------------------------------------------------------------------
    # Phase 21-23, 42-43: issuance
    # ------------------------------------------------------------------

    def issue_certificate(self, user_id: str, course_id: str) -> dict:
        eligibility = self.check_eligibility(user_id, course_id)
        if not eligibility["eligible"]:
            raise CertificationError(
                "This learner is not yet eligible for a certificate: " + "; ".join(eligibility["missing"]), 409
            )

        # Phase 21: idempotency - an existing ACTIVE certificate for this
        # (user, course) is returned as-is, never duplicated.
        existing = self.certificate_repo.get_active_for_user_course(user_id, course_id)
        if existing is not None:
            return self._to_dict(existing)

        attempt_id = eligibility["passing_attempt_id"]
        # Phase 43: race-condition safety net - if a concurrent request
        # already created a certificate for this exact attempt between
        # our check above and now, the unique DB constraint will catch
        # it; we check first to avoid the exception in the common case.
        existing_for_attempt = self.certificate_repo.get_for_attempt(user_id, course_id, attempt_id)
        if existing_for_attempt is not None:
            return self._to_dict(existing_for_attempt)

        certificate_number = self._generate_unique_certificate_number()
        verification_code = self._generate_unique_verification_code()

        from app.repositories.user_repository import UserRepository
        from app.content.course_service import CourseService

        learner = UserRepository(self.db).get_by_id(user_id)
        course = CourseService(self.db).get_course(course_id)

        try:
            certificate = self.certificate_repo.create(
                certificate_number=certificate_number, verification_code=verification_code,
                user_id=user_id, course_id=course_id, assessment_attempt_id=attempt_id,
                status="ACTIVE", performance_score=eligibility["performance_score"], certificate_version="v1",
            )
            self.db.flush()  # populate certificate.id without committing yet

            pdf_path = generate_certificate_pdf(
                certificate_id=certificate.id, certificate_number=certificate_number,
                verification_code=verification_code, learner_name=learner.name,
                course_title=course.title if course else course_id,
                issued_at=certificate.issued_at or datetime.now(timezone.utc),
                performance_score=eligibility["performance_score"],
            )
            certificate.pdf_path = str(pdf_path)
            self.db.commit()
        except Exception:
            self.db.rollback()
            # Phase 42: never leave a certificate row committed without its PDF.
            raise

        return self._to_dict(certificate)

    def _generate_unique_certificate_number(self) -> str:
        year = datetime.now(timezone.utc).year
        for _ in range(_CERT_NUMBER_MAX_RETRIES):
            candidate = generate_certificate_number(year)
            if not self.certificate_repo.certificate_number_exists(candidate):
                return candidate
        raise CertificationError("Could not generate a unique certificate number. Please try again.", 500)

    def _generate_unique_verification_code(self) -> str:
        for _ in range(_VERIFICATION_CODE_MAX_RETRIES):
            candidate = generate_verification_code()
            if not self.certificate_repo.verification_code_exists(candidate):
                return candidate
        raise CertificationError("Could not generate a unique verification code. Please try again.", 500)

    # ------------------------------------------------------------------
    # Phase 27-29: public verification
    # ------------------------------------------------------------------

    def verify(self, verification_code: str) -> dict:
        """
        Phase 27-29: public, unauthenticated, safe-fields-only. Returns
        `{"valid": false}` for any unknown code (Phase 28 - never leaks
        whether the code was almost-right or reveals DB structure), and
        `{"valid": false, "status": "REVOKED", ...}` for a revoked one
        (Phase 29 - a revoked certificate must never verify as valid,
        but the fact that it existed and was revoked IS shown, not
        hidden behind a generic invalid response).
        """
        certificate = self.certificate_repo.get_by_verification_code(verification_code)
        if certificate is None:
            return {"valid": False}

        return {
            "valid": certificate.status == "ACTIVE",
            "status": certificate.status,
            "certificate_number": certificate.certificate_number,
            "learner_name": certificate.user.name,
            "course_title": certificate.course.title,
            "issued_at": certificate.issued_at.isoformat(),
            "performance_score": certificate.performance_score,
        }

    # ------------------------------------------------------------------
    # Phase 30: revocation
    # ------------------------------------------------------------------

    def revoke(self, certificate_id: str, *, actor_user_id: str, reason: str) -> dict:
        certificate = self.certificate_repo.get(certificate_id)
        if certificate is None:
            raise CertificationError("Certificate not found.", 404)
        if not reason or not reason.strip():
            raise CertificationError("A revocation reason is required.", 400)
        if certificate.status == "REVOKED":
            return self._to_dict(certificate)  # idempotent - already revoked

        certificate.status = "REVOKED"
        certificate.revoked_at = datetime.now(timezone.utc)
        certificate.revocation_reason = reason.strip()
        certificate.revoked_by_user_id = actor_user_id
        self.db.commit()
        return self._to_dict(certificate)

    # ------------------------------------------------------------------
    # Phase 31, 36: learner-facing listing
    # ------------------------------------------------------------------

    def list_for_user(self, user_id: str) -> list[dict]:
        return [self._to_dict(c) for c in self.certificate_repo.list_for_user(user_id)]

    def get_owned(self, user_id: str, certificate_id: str):
        """Phase 31/48: ownership check for private downloads - 404 (not
        403) for a certificate that exists but belongs to someone else,
        same enumeration-safety reasoning as attempt ownership."""
        certificate = self.certificate_repo.get(certificate_id)
        if certificate is None or certificate.user_id != user_id:
            raise CertificationError("Certificate not found.", 404)
        return certificate

    @staticmethod
    def _to_dict(certificate) -> dict:
        return {
            "id": certificate.id, "certificate_number": certificate.certificate_number,
            "course_id": certificate.course_id,
            "course_title": certificate.course.title if certificate.course else certificate.course_id,
            "status": certificate.status, "issued_at": certificate.issued_at.isoformat(),
            "performance_score": certificate.performance_score,
            "revoked_at": certificate.revoked_at.isoformat() if certificate.revoked_at else None,
            "revocation_reason": certificate.revocation_reason,
        }
