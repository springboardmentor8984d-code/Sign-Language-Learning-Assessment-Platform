# Accessibility Trainer Dashboard

## Permissions

Accessibility Trainer role only, same object-level authorization as
the Instructor dashboard (`require_staff_access_to_learner`) - a
trainer only ever sees learners they have an active assignment for.

## Why this is not "the Instructor dashboard with a new title"

The Instructor dashboard frames everything around course
progress/completion/performance-score. The Trainer dashboard
deliberately frames around gesture EXECUTION - `GET
/staff/dashboard/trainer-metrics` (a distinct backend endpoint, not a
relabeled instructor one) returns: Assigned Learners, Learners With
Repeated Gesture Issues, Average Gesture Quality (the SRS
`gesture_accuracy` component specifically, not the overall performance
score), Frequent Correction Categories (aggregated across all assigned
learners' real feedback categories), Learners With Stability Issues,
Recent Training Activity.

## Learner detail (trainer mode)

The same `StaffLearnerDetail.jsx` component the instructor dashboard
uses, but rendered with `mode="trainer"`, which swaps the
"Strongest/Weakest Signs" section for "Recurring Feedback Categories"
(`GET /staff/learners/{id}/analytics/errors` - Sprint 5's real,
evidence-based feedback categories, aggregated by Sprint 6's
`compute_error_patterns`).

## Gesture Insights

The Trainer dashboard's "Frequent Correction Categories" panel answers
exactly the aggregate questions Phase 11 asks for (which correction
categories recur most) using real counts, not estimates. Per-learner
detail additionally shows which specific signs are affected by each
category. This is educational sign-formation feedback - it does not
imply and must never be presented as a medical/clinical assessment.

## Recommendations vs. Staff Notes (provenance)

`GET /staff/learners/{id}/recommendations` returns AI-generated
recommendations (Sprint 6, read-only, unchanged by this sprint).
Staff Notes (`POST /staff/learners/{id}/notes`) are a SEPARATE,
explicitly staff-authored channel - every note stores `author_id` and
`author_role` and is rendered in the UI under the "Staff Notes"
heading, distinct from the "Recommendations (AI-generated)" heading.
A trainer note never modifies, hides, or overrides an AI recommendation.

## Staff note visibility

**Staff-only.** Not exposed on any learner-facing route. See
`LearnerStaffNote`'s docstring in `app/database/models.py` for the
reasoning (a note may reference coaching context not appropriate to
surface to the learner without a review step, out of scope this sprint).
