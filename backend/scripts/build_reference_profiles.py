"""
build_reference_profiles.py
------------------------------
Sprint 5 / Phase 7-8: builds reference geometric profiles for every
model-supported STATIC sign, from REAL correctly-labeled training
samples - never hand-invented "correct" coordinates.

Input: reports/train.csv (the same real, held-out-from-test training
split Sprint 1's model_v1.joblib was trained on - 1,673 real ASL
Alphabet landmark samples, NOT synthetic data - see
docs/model_registry.md for that dataset's provenance).

Output: models/reference_profiles/reference_profiles_v{N}.json - a
versioned AI artifact, generated offline, loaded once at process
startup (never regenerated on every backend start - see
app/ai/assessment/reference_profiles.py).

For each feature (see gesture_analyzer.compute_geometric_features),
per class:
  - median (robust to outlier samples, unlike mean)
  - std (spread)
  - p10/p90 (a robust "normal range" - 10th/90th percentile, not
    min/max, so one mislabeled or oddly-posed training sample can't
    single-handedly widen the tolerance band)

Also computes DATA-DERIVED finger-state thresholds (Phase 27): the
global 33rd/66th percentile of every finger's MCP flexion angle
across the WHOLE training set (all classes, all fingers) - a
principled 3-way split of the real angle distribution into
bent/partially_bent/extended, rather than an arbitrary guess. This is
still a heuristic choice (an even 3-way percentile split, not a
value derived from any ground-truth "this is definitely bent" label -
no such label exists in the dataset), and is documented as such in
the profile file itself and in docs/sign_accuracy_assessment.md.

Usage:
    cd backend
    python scripts/build_reference_profiles.py
"""

import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.ai.assessment.gesture_analyzer import compute_geometric_features  # noqa: E402

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_TRAIN_CSV = _PROJECT_ROOT / "reports" / "train.csv"
_OUTPUT_DIR = _PROJECT_ROOT / "models" / "reference_profiles"
PROFILE_VERSION = "v1"


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    values = sorted(values)
    k = (len(values) - 1) * (pct / 100)
    f, c = int(k), min(int(k) + 1, len(values) - 1)
    if f == c:
        return values[f]
    return values[f] + (values[c] - values[f]) * (k - f)


def build_profiles() -> dict:
    if not _TRAIN_CSV.exists():
        raise FileNotFoundError(f"{_TRAIN_CSV} not found - run the dataset preprocessing pipeline first.")

    df = pd.read_csv(_TRAIN_CSV)
    feature_cols = [c for c in df.columns if c != "label"]

    per_class_features: dict[str, list[dict]] = {}
    all_mcp_angles: list[float] = []

    for _, row in df.iterrows():
        label = row["label"]
        landmarks = [row[c] for c in feature_cols]
        features = compute_geometric_features(landmarks)
        if features is None:
            continue
        per_class_features.setdefault(label, []).append(features)
        for finger in ("thumb", "index", "middle", "ring", "pinky"):
            key = f"{finger}_mcp_angle"
            if key in features:
                all_mcp_angles.append(features[key])

    profiles = {}
    for label, feature_dicts in sorted(per_class_features.items()):
        feature_names = feature_dicts[0].keys()
        profile = {"sample_count": len(feature_dicts), "features": {}}
        for name in feature_names:
            values = [f[name] for f in feature_dicts]
            profile["features"][name] = {
                "median": round(statistics.median(values), 4),
                "std": round(statistics.pstdev(values), 4) if len(values) > 1 else 0.0,
                "p10": round(_percentile(values, 10), 4),
                "p90": round(_percentile(values, 90), 4),
            }
        profiles[label] = profile

    state_thresholds = {
        "bent_max": round(_percentile(all_mcp_angles, 33), 2),
        "partial_max": round(_percentile(all_mcp_angles, 66), 2),
    }

    return {
        "profile_version": PROFILE_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "dataset_source": str(_TRAIN_CSV.relative_to(_PROJECT_ROOT)),
        "dataset_sample_count": len(df),
        "feature_definitions": (
            "See backend/app/ai/assessment/gesture_analyzer.py::compute_geometric_features "
            "for exact feature computation. All angles in degrees; all distances normalized "
            "by normalize_row() (wrist-relative, scaled by wrist-to-middle-MCP distance)."
        ),
        "state_thresholds": state_thresholds,
        "state_thresholds_method": (
            "33rd/66th percentile of every finger's MCP flexion angle across the entire "
            "training set (all classes, all fingers combined) - a principled even 3-way "
            "split of the real observed angle distribution, NOT derived from any "
            "ground-truth bent/extended label (none exists in this dataset). Documented as "
            "a heuristic choice, not a scientifically validated threshold - see "
            "docs/sign_accuracy_assessment.md section 9."
        ),
        "supported_labels": sorted(profiles.keys()),
        "profiles": profiles,
    }


def main():
    result = build_profiles()
    _OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = _OUTPUT_DIR / f"reference_profiles_{PROFILE_VERSION}.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print(f"Wrote {output_path} - {len(result['profiles'])} class profiles, "
          f"{result['dataset_sample_count']} training samples, version {PROFILE_VERSION}.")


if __name__ == "__main__":
    main()
