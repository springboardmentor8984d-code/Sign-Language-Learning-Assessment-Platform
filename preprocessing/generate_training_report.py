"""
generate_training_report.py
------------------------------
Task 3: Generate Dataset Statistics.

Reads landmarks.csv, train/validation/test.csv, and dataset_report.json
(from validator.py) to produce a single training_report.json summarizing
everything a model-training step needs to know about the dataset.
"""

import argparse
import json
from pathlib import Path

import pandas as pd


def build_training_report(reports_dir: Path) -> dict:
    landmarks_csv = reports_dir / "landmarks.csv"
    train_csv = reports_dir / "train.csv"
    val_csv = reports_dir / "validation.csv"
    test_csv = reports_dir / "test.csv"
    dataset_report_json = reports_dir / "dataset_report.json"

    for p in [landmarks_csv, train_csv, val_csv, test_csv]:
        if not p.exists():
            raise FileNotFoundError(f"{p} not found. Run the full preprocessing pipeline first.")

    full_df = pd.read_csv(landmarks_csv)
    train_df = pd.read_csv(train_csv)
    val_df = pd.read_csv(val_csv)
    test_df = pd.read_csv(test_csv)

    num_features = len([c for c in full_df.columns if c != "label"])

    failed_count = 0
    if dataset_report_json.exists():
        with open(dataset_report_json, "r", encoding="utf-8") as f:
            validation_report = json.load(f)
        failed_count = validation_report.get("no_hand_detected", 0) + validation_report.get("corrupted_or_unreadable", 0)

    report = {
        "total_samples": len(full_df),
        "number_of_classes": int(full_df["label"].nunique()),
        "samples_per_class": full_df["label"].value_counts().sort_index().to_dict(),
        "number_of_features": num_features,
        "training_set_size": len(train_df),
        "validation_set_size": len(val_df),
        "test_set_size": len(test_df),
        "failed_landmark_extraction_count": failed_count,
    }
    return report


def main():
    parser = argparse.ArgumentParser(description="Generate training_report.json from the processed dataset.")
    parser.add_argument("--reports-dir", type=str, default=None)
    args = parser.parse_args()

    project_root = Path(__file__).resolve().parents[1]
    reports_dir = Path(args.reports_dir) if args.reports_dir else project_root / "reports"

    report = build_training_report(reports_dir)

    output_path = reports_dir / "training_report.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("Training report:")
    for k, v in report.items():
        print(f"  {k}: {v}")
    print(f"\nSaved -> {output_path}")


if __name__ == "__main__":
    main()
