# Sprint 8 — Certification Data Flow

```
Learner
  |
  |  (Sprint 2/3, unchanged)
  v
Course Completion
  |  LearningPathService.get_course_progress()
  |  "viewed OR attempted" every lesson in the course
  v
Formal Assessment
  |  FormalAssessmentService.start_attempt()
  |    -> server-validated (active, attempt limit, no conflicting
  |       active attempt), server-created attempt, server-randomized
  |       + persisted item order
  |  FormalAssessmentService.submit_item()  (once per item)
  v
Trusted AI Results
  |  GestureService.predict()           <- SAME engine as Sprint 5 practice
  |  assessment_engine.assess()         <- SAME engine as Sprint 5 practice
  |    -> AssessmentItemResult (expected/predicted gesture, confidence,
  |       gesture_quality_score, stability_score, item_score, is_correct)
  |    -> persisted ONLY for meaningful captures (Phase 8); a
  |       NO_HAND/UNSTABLE/etc. frame produces no result and doesn't
  |       "use up" the item
  v
Server Score
  |  FormalAssessmentService.submit_attempt()
  |    -> final_score = weighted average of captured AssessmentItemResults
  |    -> passed = final_score >= passing_score_snapshot
  |       (the threshold frozen at attempt-start time - Phase 38)
  |    -> AssessmentAttempt.status = PASSED | FAILED
  v
Pass
  |  (only PASSED attempts feed eligibility - a FAILED attempt is
  |   preserved in history, Phase 14, but never certified)
  v
Eligibility
  |  CertificationService.check_eligibility()
  |    -> course_completed  (Sprint 2/3 LearningPathService, reused)
  |    -> assessment_passed (this attempt, or any other PASSED attempt
  |                           against an active final assessment for
  |                           the course)
  |    -> performance_requirement_met
  |         -> AnalyticsService.get_performance_score()   <- SAME formula as Sprint 6
  |            (40% Gesture Accuracy + 25% Assessment Performance +
  |             15% Lesson Completion + 10% Practice Consistency +
  |             10% Skill Improvement Rate)
  v
Certificate Issuance
  |  CertificationService.issue_certificate()
  |    -> re-validates eligibility server-side (never trusts an
  |       earlier client-visible eligibility check)
  |    -> idempotent: existing ACTIVE cert for (user, course) is
  |       returned as-is; existing cert for this exact attempt is
  |       returned as-is; DB unique constraint is the final safety net
  |    -> generate_certificate_number()   (secrets.token_hex-based)
  |    -> generate_verification_code()    (secrets.token_urlsafe-based)
  |    -> Certificate row created (status=ACTIVE), flushed for its id
  v
PDF
  |  certificate_pdf.generate_certificate_pdf()
  |    -> fpdf2 (same library as report_export_service.py)
  |    -> QR code embedded, pointing at
  |       {PUBLIC_APP_URL}/verify-certificate/{verification_code}
  |    -> written to reports/certificates/{certificate_id}.pdf
  |    -> Certificate.pdf_path set, transaction committed
  |       (PDF failure => certificate row rolled back too - Phase 42)
  v
Verification
     GET /certificates/verify/{verification_code}   <- PUBLIC, no auth
       -> {"valid": true/false, "status", "certificate_number",
           "learner_name", "course_title", "issued_at",
           "performance_score"}   <- safe fields ONLY, ever
       -> revoked certificates: valid=false, status="REVOKED"
          (never silently served as active - Phase 29)
```

## What crosses a trust boundary where

| Step | Client can influence | Client CANNOT influence |
|---|---|---|
| Start attempt | Which assessment_id to start | attempt_id, item order, expires_at |
| Item capture | The raw image bytes only | predicted_gesture, confidence, gesture_quality_score, item_score, stability_score |
| Final submit | Nothing (empty request body) | score, passed, status |
| Eligibility check | Which course_id to check | Every boolean in the response - always server-recomputed |
| Certificate issuance | Which course_id to issue for | certificate_number, verification_code, performance_score (snapshotted server-side), whether a NEW certificate is even created (idempotency logic) |
| Verification | The verification_code (public, code is the whole point) | Nothing - read-only, no mutation possible via this endpoint |
| Revocation | (Admin only) the reason string | status transition logic itself (idempotent no-op if already revoked) |

Every arrow in the diagram above corresponds to a real function call in
the codebase, traceable via the "Executable reference" lines at the
top of `docs/formal_assessment.md` and `docs/certification.md` - this
document is the narrative overview, not an independent source of
truth.
