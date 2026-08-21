# Assessment Engine Audit (Sprint 5, Phase 0)

Read directly from the pre-Sprint-5 code, not assumed.

## How each current metric is actually calculated

| Metric | Where | How | Classification |
|---|---|---|---|
| `confidence` | `predictor.py` | `max(model.predict_proba(features))` - the RandomForest's own probability for its top class. | **REAL** (a genuine model output) but **conflated with quality** downstream - see Phase 1 finding below. |
| `correct` | `assessment_service.py` | `predicted_sign.strip().lower() == expected_sign.strip().lower()` | **REAL**, simple and correct as far as it goes. |
| `stability_score` | `realtime_pipeline.py::get_stability_score()` | `1 - (unstable_frame_count / (stable_window + unstable_frame_count))` | **REAL** - a genuine measure of how steady the temporal prediction was, unrelated to hand geometry. |
| `overall_assessment_score` | `assessment_service.py` | `0.5*correct + 0.3*confidence + 0.2*stability` | **REAL but conflates concepts** - "confidence" here stands in for gesture quality, which is exactly Sprint 1's own docstring already flagged as a limitation (see `docs/model_registry.md`). |
| Finger state (`extended`/`curled`) | `finger_state.py::get_finger_states()` | Binary rule: `tip_distance_from_wrist > mcp_distance_from_wrist * 1.15`. | **RULE-BASED, HARDCODED heuristic, self-documented as such.** No joint angles, no partially-bent state, no orientation awareness. Exactly the kind of rule Sprint 5's Phase 5 explicitly says not to ship as "production ready." |
| "Expected" finger shape per letter | `alphabet_content.py`'s `expected_fingers` dict | **HARDCODED** by a human at content-authoring time (Sprint 2), documented then as "an approximate, heuristic reference... not what the AI model uses to predict." | **HARDCODED / PLACEHOLDER** - never derived from real training data, exactly what Sprint 5 Phase 7 requires fixing. |
| Feedback messages | `feedback_engine.py` | 3 rules in a fixed list: wrong-gesture message, finger-deviation message (diffing actual vs. the hardcoded `expected_fingers`), and a generic "nice work" message. | **RULE-BASED**, no severity, no priority/ranking, no distinction between "uncertain evidence" and "confident correction," no dedicated states for `NO_HAND`/`UNSTABLE`/`LOW_CONFIDENCE` (those are handled elsewhere, as plain frame-status strings - see below). |
| `NO_HAND`/`NO_PERSON`/etc. feedback | `frame_validators.py` + `realtime_pipeline.py` | Plain string frame-status codes (`"no_person"`, `"no_hand"`, ...), translated to display text only in the frontend's `STATUS_LABELS` map (`Practice.jsx`). | **REAL**, but not unified with the attempt-level feedback engine - two separate feedback surfaces (live-frame status text vs. submitted-attempt feedback messages) that Sprint 5's Phase 12 state machine should bring under one model. |
| Assessment persistence | `database/models.py::AssessmentRecord` | `confidence`, `stability_score`, `overall_score`, `feedback` (JSONB list of strings) - no separate quality score, no component breakdown, no versioning of what produced the score. | **REAL**, needs additive columns (Phase 17), not a rewrite. |

## No duplicated logic found

`finger_state.py` and `feedback_engine.py` are each single-purpose,
not reimplemented elsewhere. `normalize_row()` (used for both training
and live inference) is the one function every geometry calculation
must reuse rather than re-deriving landmark scaling.

## The core Phase 1 finding

`overall_assessment_score`'s 0.3 weight on `confidence` is standing in
for "how well-formed was the gesture," but classifier confidence
literally answers a different question ("how sure is the model of its
top guess," which can be high even for a poorly-formed but
unambiguous-looking shape, or low for a well-formed shape captured at
a bad angle). Sprint 5 must introduce a genuinely separate
`gesture_quality_score` derived from interpretable hand geometry, and
stop using `confidence` as a proxy for it.

## What Sprint 5 must NOT touch

- `predictor.py`'s model call, `normalize_row()`, `frame_validators.py`,
  `realtime_pipeline.py`'s temporal stability algorithm - all REAL,
  working, and out of scope to rebuild.
- The RandomForest model itself (`model_v1.joblib`).
- The existing `AssessmentRecord`/`AttemptResponse` fields already in
  use - Sprint 5 adds fields, it does not remove or repurpose them
  (`docs/sign_accuracy_assessment.md` documents exactly which fields
  are additive).
