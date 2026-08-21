"""
normalize_landmarks.py
------------------------
Task 1: Normalize the Landmark Dataset.

Reads reports/landmarks.csv (63 raw x,y,z values + label per row) and
writes reports/normalized_landmarks.csv using a wrist-relative +
hand-size-scaled normalization strategy:

  1. Translate: subtract the wrist (landmark 0) from every point, so
     the wrist becomes the origin (0,0,0). This removes sensitivity to
     WHERE the hand is in the frame.
  2. Scale: divide x,y by the distance between the wrist (landmark 0)
     and the middle-finger MCP joint (landmark 9), a stable proxy for
     hand size. This removes sensitivity to hand size / distance from
     the camera (a hand close to the camera and a hand far away
     produce comparable feature vectors after this step).
  3. z is translated (wrist-relative) but not re-scaled, since
     MediaPipe's z is already a relative depth value, not on the same
     scale as x/y in pixels.

This is the same strategy already implemented and unit-verified in
the Weekend Sprint bonus normalization work - this script applies it
to the full CSV instead of a single frame.
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

# The single source of truth for normalization lives in the AI module
# so training-time and inference-time normalization never drift apart.
_BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from app.ai.ml.preprocessing.normalization import NUM_LANDMARKS, normalize_row  # noqa: E402


def normalize_csv(input_csv: Path, output_csv: Path):
    df = pd.read_csv(input_csv)
    feature_cols = [c for c in df.columns if c != "label"]

    if len(feature_cols) != NUM_LANDMARKS * 3:
        raise ValueError(
            f"Expected {NUM_LANDMARKS * 3} feature columns, found {len(feature_cols)}. "
            "Is this really a landmarks.csv from dataset_builder.py?"
        )

    normalized_rows = []
    for _, row in df.iterrows():
        raw_values = row[feature_cols].tolist()
        normalized_rows.append(normalize_row(raw_values) + [row["label"]])

    out_df = pd.DataFrame(normalized_rows, columns=feature_cols + ["label"])
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    out_df.to_csv(output_csv, index=False)
    return out_df


def main():
    parser = argparse.ArgumentParser(description="Normalize landmarks.csv (wrist-relative + hand-size scaled).")
    parser.add_argument("--input", type=str, default=None)
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[1]
    input_csv = Path(args.input) if args.input else project_root / "reports" / "landmarks.csv"
    output_csv = Path(args.output) if args.output else project_root / "reports" / "normalized_landmarks.csv"

    if not input_csv.exists():
        raise FileNotFoundError(
            f"{input_csv} not found. Run scripts/dataset_builder.py (or POST /preprocess) first."
        )

    print(f"Reading  : {input_csv}")
    out_df = normalize_csv(input_csv, output_csv)
    print(f"Wrote    : {output_csv}")
    print(f"Rows     : {len(out_df)}")
    print(f"Classes  : {sorted(out_df['label'].unique().tolist())}")


if __name__ == "__main__":
    main()
