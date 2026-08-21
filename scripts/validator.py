"""
validator.py
--------------
Task 3: Dataset Validation.

Generates a data-quality report distinguishing "no hand detected"
from "corrupted / unreadable image" - these are different failure
modes and worth tracking separately. Exports dataset_report.json.
"""

import argparse
import json
from pathlib import Path

from dataset_utils import find_datasets_dir
from extract_landmarks import create_hand_detector, iter_dataset_samples


def build_report(records: list[dict]) -> dict:
    total = len(records)
    successful = sum(1 for r in records if r["status"] == "success")
    no_hand = sum(1 for r in records if r["status"] == "no_hand")
    unreadable = sum(1 for r in records if r["status"] == "unreadable")
    success_pct = round((successful / total) * 100, 2) if total else 0.0

    return {
        "total_images_processed": total,
        "successful_detections": successful,
        "no_hand_detected": no_hand,
        "corrupted_or_unreadable": unreadable,
        "success_percentage": success_pct,
    }


def main():
    parser = argparse.ArgumentParser(description="Validate the ASL dataset's landmark-extraction quality.")
    parser.add_argument("--datasets-dir", type=str, default=None)
    parser.add_argument("--output", type=str, default=None)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    datasets_dir = Path(args.datasets_dir) if args.datasets_dir else find_datasets_dir(Path(__file__).parent)
    output_path = Path(args.output) if args.output else datasets_dir.parent / "reports" / "dataset_report.json"

    print(f"Using datasets directory: {datasets_dir}")
    print("Running validation pass...\n")

    hands_detector = create_hand_detector()
    try:
        records = list(iter_dataset_samples(datasets_dir, hands_detector=hands_detector, limit=args.limit))
    finally:
        hands_detector.close()

    report = build_report(records)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("Validation report:")
    for key, value in report.items():
        print(f"  {key:<25}: {value}")
    print(f"\nSaved -> {output_path}")


if __name__ == "__main__":
    main()
