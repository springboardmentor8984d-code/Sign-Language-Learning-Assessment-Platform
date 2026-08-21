# Sign Accuracy Assessment

Sprint 5: upgrades gesture assessment from "predicted_label + confidence
+ correct/incorrect" into geometry-based quality scoring with
explainable, evidence-based feedback - without touching the RandomForest
classifier, MediaPipe pipeline, or Sprint 1's performance work.

## 1. Why classifier confidence != gesture accuracy

`RandomForestClassifier.predict_proba()` answers "how sure is the model
its top guess is right," which is a statement about the model's
certainty given its training distribution - not a statement about how
well-formed the learner's hand-shape is. A confident-looking but
subtly wrong hand-shape can still score high confidence if it's
unambiguous relative to other classes; a well-formed hand-shape
captured at an awkward angle can score lower confidence despite being
correct. `docs/assessment_engine_audit.md` documents exactly where the
old code conflated these. Sprint 5 keeps `classification_confidence`
(the old `confidence` field, exposed under its clearer name too) and
introduces a genuinely separate `gesture_quality_score`, derived from
interpretable hand geometry compared against real reference data.

## 2. Geometric features

Computed once per attempt from the same normalized 63-value landmark
vector the classifier already uses (`app/ai/assessment/gesture_analyzer.py::compute_geometric_features`):
finger MCP/DIP flexion angles (5 fingers x 2 joints = 10 angles),
4 adjacent fingertip distances, thumb-to-palm distance, and average
finger spread. All angles in degrees, all distances normalized
(inherited from `normalize_row()`'s wrist-relative scaling - never raw
pixels, so moving closer to/further from the camera doesn't change
the numbers).

## 3. Finger-state calculation

`gesture_analyzer.get_finger_states()` classifies each finger into
`extended` / `partially_bent` / `bent` from its real MCP joint angle
against data-derived thresholds (see §9) - not the old
tip-distance-from-wrist binary heuristic. The thumb uses its own joint
chain (CMC->MCP->IP->TIP), since its range of motion and joint
structure genuinely differ from the other four fingers.

## 4. Reference profiles

Built offline (`scripts/build_reference_profiles.py`) from
`reports/train.csv` - 1,673 REAL labeled training samples, the same
data `model_v1.joblib` was trained on. For each of the 24
model-supported static letters, every geometric feature gets a
median/std/p10/p90 from the real per-class sample distribution -
nothing hand-invented. Stored as a versioned artifact
(`models/reference_profiles/reference_profiles_v1.json`), loaded once
and cached (`reference_profiles.py`), never rebuilt at request time or
from synthetic data.

## 5. Deviation analysis

`deviation_analysis.py` flags a feature as deviating only when the
live value falls outside the reference's p10-p90 band (not just "off
the median") - the range 80% of real correct samples actually fell
into. Severity scales from the evidence threshold up to a capped
maximum; deviations below that threshold aren't reported at all
(Phase 9's "don't invent a precise correction from ordinary noise").

## 6. Gesture quality score

```
gesture_quality_score =
    0.55 * finger_configuration_score   (from joint-angle deviations)
  + 0.35 * shape_score                  (from fingertip-distance/spread deviations)
  + 0.10 * orientation_score            (validity check only - see §9's orientation note)
```

All components 0-100 (Phase 13's chosen convention for every NEW
Sprint 5 field). Finger configuration is weighted highest since joint
angles are the most direct, best-evidenced signal for "is the hand
shaped right." If no reference profile exists for the expected sign
(shouldn't happen for a practice-enabled lesson, but handled
defensively), quality falls back to `classification_confidence * 100`
rather than fabricating a geometry score with nothing to compare
against.

## 7. Feedback states (Phase 12 state machine)

Priority order, highest first - a later state is only reached if
nothing earlier matched:

`NO_PERSON` > `MULTIPLE_PEOPLE` > `NO_HAND` > `PARTIAL_HAND` >
`UNSTABLE` > `LOW_CONFIDENCE` > `WRONG_GESTURE` >
`CORRECT_BUT_IMPROVABLE` / `CORRECT`

The first four states come from the existing live-pipeline frame
status (unchanged from Sprint 1/2) - `assess()` accepts a
`frame_status` parameter for this, even though today's
`submit_attempt` call site only ever passes `"ok"` (a `NoHandDetectedError`
already short-circuits earlier for a no-hand photo) - the policy layer
is ready to receive a real status from the live pipeline without its
own logic changing later. `UNSTABLE`/`LOW_CONFIDENCE` never produce a
precise finger-position correction (Phase 24) - only a general retry
message, since low stability/confidence genuinely doesn't tell you
*which* finger is wrong.

## 8. Scoring formula (one attempt, NOT the platform-level learner score)

```
overall_assessment_score =
    0.40 * is_correct (0 or 1)
  + 0.35 * gesture_quality_score / 100
  + 0.15 * classification_confidence
  + 0.10 * stability_score (0-1)
```
Scaled to 0-100 internally; the legacy `AttemptResponse.overall_assessment_score`
field stays 0-1 for frontend backward compatibility (see
`app/schemas/attempt.py`'s comment). This is explicitly Sprint 5's
ONE-ATTEMPT score - the platform-level 40/25/15/10/10 learner
performance formula from the SRS is out of scope this sprint.

## 9. Thresholds - what's data-derived vs. heuristic

- **Finger-state bent/partial/extended boundaries**: DATA-DERIVED - the
  33rd/66th percentile of every finger's real MCP angle across the
  whole training set. Still a heuristic *choice* (an even 3-way split,
  not tied to any ground-truth "definitely bent" label, since none
  exists in this dataset) - documented as such in the profile file's
  own `state_thresholds_method` field.
- **Deviation evidence threshold, severity scaling**: HEURISTIC,
  labeled as such in `deviation_analysis.py`.
- **`QUALITY_CORRECT_THRESHOLD` (80), `STABILITY_UNSTABLE_THRESHOLD`
  (0.5)**: HEURISTIC - decisions about how to react to a score, not
  statistical properties to derive from data. Centralized as named
  constants in `assessment_engine.py`, not scattered magic numbers.
- **Orientation score**: deliberately NOT a graded accuracy score -
  see `feedback_rules.orientation_score()`'s docstring. MediaPipe's 2D
  landmarks don't support a reliable per-sign "correct rotation"
  reference, so this component only confirms the geometry was
  computable at all (100) or wasn't (0) - claiming finer precision
  would be fabricating certainty the data can't support.

## 10. Known limitations

See `docs/assessment_limitations.md` for the full list (landmark
noise, camera perspective, occlusion, dataset bias, static-sign-only
scope, no human-labelled correction ground truth) and
`docs/handedness_strategy.md` for the left/right-hand limitation
specifically.

## Performance

Measured directly: `assessment_engine.assess()` averages **0.056ms per
call** (200 calls against a real test sample) - negligible next to
Sprint 1's measured ~2-18ms MediaPipe/model costs. Reference profiles
load once and are cached (`reference_profiles.py`); no per-frame disk
I/O was introduced. Sprint 1's FPS work is untouched - `assess()` is
only ever called once per submitted attempt (`submit_attempt`), never
on the high-frequency live-frame path.
