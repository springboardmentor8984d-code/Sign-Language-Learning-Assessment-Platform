# Handedness Strategy

Audited directly from the code (Phase 26) - no handedness canonicalization
exists anywhere in this pipeline, at any stage:

- **Dataset (ASL Alphabet)**: the public dataset this model was trained
  on is predominantly right-hand images; there's no per-sample
  handedness label in `reports/train.csv`/`test.csv` (just 63
  landmark coordinates + a letter label).
- **`normalize_row()`** (training and inference, shared): wrist-relative
  translation + scale normalization only - it does not detect or flip
  handedness.
- **MediaPipe Hands** (`predictor.py`, `frame_validators.py`): configured
  with `max_num_hands=1`; whichever hand it detects (left or right) is
  used as-is, unflipped.
- **This sprint's geometry module** (`landmark_geometry.py`,
  `gesture_analyzer.py`): operates purely on landmark indices/angles
  and has no concept of handedness either - it's agnostic in the sense
  that it doesn't know or care, not in the sense that it's been made
  robust to both hands.

## What this means in practice

The model - and now the reference profiles built from the same
training data - are implicitly right-hand-biased. A learner signing
with their **left hand** will produce a landmark geometry that is the
mirror image of what the model/profiles expect, which will genuinely
look "wrong" to the classifier and to the new gesture-quality scoring,
even for a correctly-formed sign. This is a real, inherited limitation
- not something Sprint 5 introduced, but also not something Sprint 5
was in scope to fix (that would mean either mirroring left-hand input
before scoring, or building a second, left-hand reference profile set
- both real engineering work belonging to a dedicated fix, not a
side-effect of an assessment-feedback sprint).

## What Sprint 5 did NOT do

Per the explicit instruction not to silently flip landmarks unless it
matches how the model was trained: Sprint 5 does not add any left-hand
mirroring logic. Doing so without verifying it actually matches the
original dataset's real hand-distribution (unknown/unverified - no
handedness label exists to check against) would risk silently
degrading right-hand accuracy to "fix" an assumption that might not
even be correct.

## Recommendation for a future sprint

1. Check whether MediaPipe's own handedness classification output
   (`multi_handedness`, available in the raw `Hands.process()` result
   but not currently plumbed through `predictor.py`/`frame_validators.py`)
   can be captured going forward.
2. If it can, log/attach it to new training data collection, so a
   future retraining pass could either (a) build separate reference
   profiles per handedness, or (b) canonicalize all input to one
   handedness with a verified, dataset-consistent mirror transform.
3. Until then, treat this as a known, documented limitation - see
   `docs/assessment_limitations.md`.
