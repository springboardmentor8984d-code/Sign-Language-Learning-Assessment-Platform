# Assessment Engine Limitations

Explicit, honest limitations of Sprint 5's sign accuracy assessment
engine - not hedging, an actual list of what it cannot do.

## MediaPipe landmark noise

MediaPipe's 21-point hand landmarks are themselves an estimate, not a
ground-truth skeletal measurement - they carry frame-to-frame jitter,
especially for landmarks near the frame edge, in poor lighting, or on
smaller/faster-moving hands. Every angle and distance computed in
`gesture_analyzer.py` inherits this noise. The temporal stability
system (Sprint 1, unchanged) exists precisely to require a *held*
gesture before assessment runs, which reduces (does not eliminate)
the impact of single-frame landmark noise on the final score.

## Camera perspective

All geometry here is computed from 2D (x,y) landmark positions (see
`landmark_geometry.distance()`'s docstring on why z is avoided - it's
a much noisier depth estimate). A hand held at an angle to the camera
projects differently than one held flat-on, which can shift measured
angles/distances even for an objectively correct hand-shape. The
reference profiles' p10-p90 tolerance bands absorb *some* of this
(real training photos weren't all shot at a perfectly identical angle
either), but a sufficiently oblique camera angle can still push a
correct sign's geometry outside the learned normal range.

## Occlusion

If part of the hand is occluded (by another finger, poor framing, or
low light), MediaPipe still outputs 21 landmark coordinates - it does
not reliably signal "I'm guessing here." A partially-occluded hand can
therefore produce plausible-looking but wrong geometry without any
explicit low-confidence signal from the landmark extraction step
itself (as opposed to the classifier's own confidence, which is a
separate, if imperfect, signal - see `docs/sign_accuracy_assessment.md` §1).

## Training dataset bias

Reference profiles are built from the ASL Alphabet dataset used to
train `model_v1.joblib` - see `docs/model_registry.md` for its
composition. Whatever bias that dataset has (lighting conditions,
camera setup, participant hand sizes/skin tones, and - per
`docs/handedness_strategy.md` - handedness) is inherited directly into
the reference profiles' "normal range," since they're computed from
the exact same images.

## Static-sign limitation

The reference-profile/deviation-analysis approach only works for a
single, held, static hand-shape - exactly the classifier's own
limitation (see `docs/model_registry.md`). It is explicitly NOT used
for J/Z or any future dynamic sign - `docs/course_learning_architecture.md`'s
Phase 9 capability check rejects those before an assessment attempt
can even begin (Phase 25's explicit requirement).

## No human-labelled correction ground truth

This is the most important limitation for interpreting
`app/ai/evaluation/evaluate_assessment.py`'s output correctly: the
dataset has class labels (this image is "A"), but no human annotation
of *why* a borderline sample might look off, or whether a specific
generated feedback message is actually the right advice for that
sample. The evaluation script can and does report the SCORING
PIPELINE's behavior on real data (accuracy, quality-score
distribution, state distribution, failure cases) - it cannot and does
not claim that any specific piece of feedback TEXT was verified
correct by a human ASL expert. Treat generated feedback as a
data-informed heuristic aid, not a certified correction.

## Orientation scoring is conservative by design

Not a limitation to be "fixed" so much as a deliberate scope boundary
- see `docs/sign_accuracy_assessment.md` §9. 2D landmarks do not
support a reliable graded "correct rotation" measurement, so
`orientation_score` only confirms geometry was computable, not that
the hand's rotation matched some sign-specific expectation.

## Reference profile freshness

`Lesson.recognition_available` and the reference profiles themselves
are snapshots taken at seed/generation time (Sprint 3's
`recognition_available` design, extended here) - if the model is
retrained, `scripts/build_reference_profiles.py` must be re-run, or
the quality scoring will silently keep comparing against a
now-outdated reference. There is no automatic staleness detection for
this in Sprint 5.
