"""
evaluate_assessment.py
-------------------------
Sprint 5 / Phase 28: offline evaluation of the assessment engine
against real, held-out test data (reports/test.csv - the same split
used to evaluate model_v1.joblib in Sprint 1, never used for training
or for building reference profiles).

Reports what CAN be quantitatively evaluated:
  - classifier accuracy on this test set (already known from Sprint 1,
    recomputed here for a single-command sanity check)
  - gesture_quality_score distribution (min/median/p90/max) when each
    test sample is scored against its OWN true label's reference
    profile (i.e. "if a learner's hand matched this real sample,
    what quality score would they get")
  - feedback-state distribution across the test set
  - per-class quality score summary (which letters produce more
    deviations even among real, correctly-labeled samples - useful
    for spotting a reference profile that's too tight/noisy)

Explicitly NOT evaluated here (Phase 28's honesty requirement): there
is no human-labelled ground truth for "was this specific piece of
feedback text correct/helpful" in this dataset - the test.csv only has
class labels, not per-sample correction judgments. This script cannot
and does not claim to validate feedback CONTENT, only the scoring
pipeline's behavior on real data.

Usage:
    cd backend
    python -m app.ai.evaluation.evaluate_assessment
"""

import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from app.ai.assessment import assessment_engine  # noqa: E402
from app.ai.ml.inference.model_loader import load_latest_model  # noqa: E402

_TEST_CSV = Path(__file__).resolve().parents[4] / "reports" / "test.csv"


def evaluate():
    df = pd.read_csv(_TEST_CSV)
    feature_cols = [c for c in df.columns if c != "label"]
    model, model_version = load_latest_model()

    correct_predictions = 0
    quality_scores = []
    state_counts = Counter()
    per_class_quality = defaultdict(list)
    failure_cases = []

    for _, row in df.iterrows():
        true_label = row["label"]
        landmarks = row[feature_cols].tolist()
        predicted = model.predict([landmarks])[0] if model is not None else None
        is_correct = predicted == true_label
        if is_correct:
            correct_predictions += 1

        confidence = float(max(model.predict_proba([landmarks])[0])) if model is not None else None

        result = assessment_engine.assess(
            expected_sign=true_label, predicted_sign=predicted, classification_confidence=confidence,
            landmarks=landmarks, frame_status="ok", stability_score_0_1=1.0,  # offline eval: assume perfect stability
            model_version=model_version, confidence_threshold=0.6,
        )
        quality_scores.append(result.gesture_quality_score)
        state_counts[result.state] += 1
        per_class_quality[true_label].append(result.gesture_quality_score)

        if not is_correct or result.state not in ("CORRECT", "CORRECT_BUT_IMPROVABLE"):
            failure_cases.append({
                "true_label": true_label, "predicted": predicted, "state": result.state,
                "quality": result.gesture_quality_score, "confidence": confidence,
            })

    total = len(df)
    print(f"Evaluated {total} real test samples from {_TEST_CSV.name} (model_version={model_version})\n")

    print(f"Classifier accuracy: {correct_predictions / total * 100:.2f}% ({correct_predictions}/{total})\n")

    print("Gesture quality score distribution (own-label reference, all samples):")
    print(f"  min={min(quality_scores):.1f}  median={statistics.median(quality_scores):.1f}  "
          f"p90={sorted(quality_scores)[int(total * 0.9)]:.1f}  max={max(quality_scores):.1f}\n")

    print("Feedback-state distribution:")
    for state, count in state_counts.most_common():
        print(f"  {state}: {count} ({count / total * 100:.1f}%)")
    print()

    print("Per-class median gesture quality (own-label reference):")
    for label in sorted(per_class_quality.keys()):
        scores = per_class_quality[label]
        print(f"  {label}: median={statistics.median(scores):.1f}  n={len(scores)}")
    print()

    print(f"Failure cases (misclassified OR state outside CORRECT/CORRECT_BUT_IMPROVABLE): "
          f"{len(failure_cases)} / {total}")
    for fc in failure_cases[:10]:
        print(f"  true={fc['true_label']} predicted={fc['predicted']} state={fc['state']} "
              f"quality={fc['quality']:.1f} confidence={fc['confidence']}")
    if len(failure_cases) > 10:
        print(f"  ... and {len(failure_cases) - 10} more")

    print("\nNOTE: this evaluates the SCORING PIPELINE's behavior on real labeled data. "
          "It does NOT validate the CONTENT of any specific feedback message - no "
          "human-labelled 'this correction was helpful/accurate' ground truth exists "
          "in this dataset. See docs/assessment_limitations.md.")


if __name__ == "__main__":
    evaluate()
