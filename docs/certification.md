# Sprint 8 — Certification

Executable reference: `app/services/certification_service.py`,
`app/services/certificate_pdf.py`, `app/core/security.py` (number/code
generation).

## Eligibility (Phase 17-18)

`CertificationService.check_eligibility(user_id, course_id)` combines
three independently-sourced, server-computed conditions - nothing here
is invented or accepted from a client:

| Condition | Source | Reused, not reimplemented |
|---|---|---|
| `course_completed` | `LearningPathService.get_course_progress()` | Sprint 2/3, unchanged |
| `assessment_passed` | Any active `final_course_assessment` definition for the course with a `PASSED` `AssessmentAttempt` for this learner | Sprint 8 (this sprint) |
| `performance_requirement_met` | `AnalyticsService.get_performance_score()["overall_score"] >= 50` | Sprint 6's SRS formula, called through unchanged - **not** recalculated here |

`MINIMUM_PERFORMANCE_SCORE = 50.0` is a HEURISTIC constant, centralized
in `certification_service.py` (same "labeled, not silent" convention
Sprint 6 established).

A course may briefly have more than one *active* final-assessment
definition (e.g. mid-versioning per Phase 38's "create a new
definition instead of editing a scored one" policy) - eligibility
checks a passing attempt against **any** of them, not just whichever
was created most recently. This was an actual bug caught by
`tests/test_certification.py::test_certificate_numbers_and_verification_codes_are_unique_across_learners`
during development (two learners, two separately-created active
definitions for the same course - the naive "most recent" lookup
picked the wrong definition for the first learner) and fixed before
shipping.

The response is always fully explainable:

```json
{
  "eligible": false,
  "requirements": {
    "course_completed": true,
    "assessment_passed": false,
    "performance_requirement_met": true
  },
  "missing": ["Pass the final course assessment."]
}
```

## Issuance (Phase 21, 42-43)

`CertificationService.issue_certificate()`:

1. **Recomputes eligibility from scratch** - never trusts a client's
   earlier eligibility check, a cached value, or elapsed time since one.
2. **Idempotency, common case**: if the learner already has an
   `ACTIVE` certificate for this course, that exact certificate is
   returned - no new row, no new PDF, regardless of how many times the
   "Get Certificate" button is clicked.
3. **Idempotency, race-condition case** (Phase 43): a second check
   against the specific `(user_id, course_id, assessment_attempt_id)`
   combination catches a concurrent duplicate request that slipped
   past check #2; the database's own unique constraint
   (`uq_certificates_user_course_attempt`) is the final backstop if
   even that race is lost.
4. Only after both checks find nothing does a new certificate get
   created: unique number + code generated (below), PDF built, `pdf_path`
   set, and the whole thing committed in one transaction (Phase 42) -
   if PDF generation throws, the certificate row is rolled back too,
   so "certificate exists in the DB but has no PDF" can't happen.

A learner passing a **later, separate** attempt after their first
certificate was revoked, or retaking after a course changed, is a
legitimate new issuance event, not a duplicate - the design
deliberately keys idempotency off "this specific passing attempt has
already produced a certificate," not "this learner has ever gotten a
certificate for this course, full stop."

## Certificate Number (Phase 22)

Format: `SLP-<year>-<8 uppercase hex chars>`, e.g. `SLP-2026-0A8FF078`.

- The 8-character suffix is `secrets.token_hex(4)` (32 bits) - random,
  not a sequential counter, so a batch of recently-issued certificates
  never leaks how many total certificates exist via
  enumeration (`CERT-1041`, `CERT-1042`, ...).
- Not itself a security credential - printable, sayable, fine to put
  on a resume. Uniqueness is enforced by a DB constraint plus a
  bounded retry loop (`_generate_unique_certificate_number`, 5
  attempts) in case of an astronomically unlikely collision.

## Verification Code Strategy (Phase 23)

`secrets.token_urlsafe(32)` - 256 bits of OS-CSPRNG randomness,
**never** `random.randint()`/`uuid.uuid4()`-as-a-guess-target. This is
the actual lookup secret behind `GET /certificates/verify/{code}` -
deliberately a **different string** from the certificate number (see
`app/core/security.py`'s module comment for the full reasoning): the
number is meant to be shared/displayed; the code is what makes
verification meaningful rather than "look up by public serial number."
Uniqueness enforced the same way as the certificate number (DB
constraint + bounded retry).

**Why not just a hash of something?** A hash-based scheme (e.g. HMAC of
certificate id + secret key) was considered and rejected: it would tie
verification to the server's secret key ever staying the same and
never being rotated, and offers no benefit over a stored, independently
random 256-bit token for this use case (the token is opaque either
way; a hash doesn't need to be *derived* from anything since it isn't
being verified against a client-held secret, unlike a password).

## PDF (Phase 24-26, 44)

Reuses `fpdf2` (`report_export_service.py`'s existing library) - no
second PDF dependency. Contents: platform name, "Certificate of
Completion" title, learner name, course title, an accurate bounded
claim ("satisfied the required formal assessment criteria on the
SignPath platform" - never "certified interpreter" or any claim beyond
what was actually assessed), issue date, performance score, certificate
number, verification URL (text) + QR code (image, via the new `qrcode`
dependency). **Never included**: password, email, internal database
IDs, JWT/token data.

**File storage** (Phase 44): `certificate_pdf.py::_storage_path_for()`
is the *only* function in the codebase that turns a certificate ID
into a filesystem path - `reports/certificates/{certificate_id}.pdf`,
filename always the certificate's own server-generated UUID, never a
learner-supplied string. `read_certificate_pdf()` is the only read
path, and only ever takes a certificate ID that's already been proven
to belong to the requesting learner (or is the target of an authorized
admin action) by the caller. This single choke-point means swapping to
cloud object storage later is a change to one file, not every call
site that touches a certificate PDF.

## QR (Phase 26)

`qrcode.make(verification_url)`, where `verification_url =
f"{PUBLIC_APP_URL}/verify-certificate/{verification_code}"`.
`PUBLIC_APP_URL` is a real, environment-configurable setting
(`app/core/config.py`, defaults to `http://localhost:5173` for local
dev) - never a hardcoded `localhost` baked into the PDF-generation
code itself, so a production deployment only needs to set one
environment variable for every future certificate to carry the correct
public URL.

## Verification API (Phase 27-29)

`GET /certificates/verify/{verification_code}` - **no authentication
required**, by design; this is meant to be opened by anyone with the
link or QR code, logged in or not.

- **Valid, active certificate**: `{"valid": true, "status": "ACTIVE", "certificate_number", "learner_name", "course_title", "issued_at", "performance_score"}`.
- **Unknown code** (Phase 28): `{"valid": false}` - no other field, no
  hint about why, no distinction between "malformed" and "well-formed
  but never issued."
- **Revoked certificate** (Phase 29): `{"valid": false, "status": "REVOKED", ...same safe fields...}` -
  the fact that it *was* a real, now-revoked certificate is shown (not
  collapsed into the same response as "never existed"), but `valid` is
  unambiguously `false` either way, so no caller can mistake a revoked
  certificate for an active one by checking only the `status` field.

**Never returned by this endpoint**: email, user ID, raw assessment
item results, private progress data, or anything else beyond the
fields listed above.

## Revocation (Phase 30)

Administrator-only (`require_role(UserRole.administrator)`, same
dependency every other admin-only route uses). Requires a non-empty
`reason` (rejected with 400 otherwise). Persists `revoked_at`,
`revocation_reason`, and `revoked_by_user_id` - the certificate row is
never deleted, only its `status` changes to `REVOKED`, so historical
verification continues to show it (as revoked, not as if it never
existed - Phase 20). Logged via the existing Sprint 7 `AuditLog`
mechanism as `CERTIFICATE_REVOKED`.

## Download / Privacy (Phase 31, 48)

`GET /certificates/{id}/download` requires authentication and
ownership - `CertificationService.get_owned()` returns 404 (not 403)
for a certificate that exists but belongs to a different learner, the
same enumeration-safety choice used throughout Sprint 4's ownership
checks. Admin access to arbitrary certificates goes through the
`/admin/certificates` listing endpoint instead, not this learner-scoped
download route.
