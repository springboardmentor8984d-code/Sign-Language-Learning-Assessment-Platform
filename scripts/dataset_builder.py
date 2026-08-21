"""
dataset_builder.py
--------------------
Task 2: Dataset Builder.

Calls the landmark extraction from extract_landmarks.py, builds the
column names (x0,y0,z0,...,x20,y20,z20,label), and stores every
successfully-processed sample into landmarks.csv - the single source
of truth for model training.
"""

import argparse
import csv
from pathlib import Path

from dataset_utils import find_datasets_dir
from extract_landmarks import NUM_LANDMARKS, create_hand_detector, iter_dataset_samples


def csv_header() -> list[str]:
    header = [f"{axis}{i}" for i in range(NUM_LANDMARKS) for axis in ("x", "y", "z")]
    header.append("label")
    return header


def build_dataset(datasets_dir: Path, output_csv: Path, limit: int | None = None):
    """
    Runs extraction once, writes successful samples to output_csv, and
    returns the full list of per-image records (including failures) so
    a caller (e.g. preprocessing_service.py) can hand that same list to
    validator.build_report() without re-running MediaPipe a second time.
    """
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    hands_detector = create_hand_detector()

    records = []
    written = 0

    try:
        with open(output_csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(csv_header())

            for record in iter_dataset_samples(datasets_dir, hands_detector=hands_detector, limit=limit):
                records.append(record)
                if record["status"] == "success":
                    writer.writerow(record["landmarks"] + [record["label"]])
                    written += 1
    finally:
        hands_detector.close()

    return records, written


def main():
    parser = argparse.ArgumentParser(description="Build landmarks.csv from the ASL dataset.")
    parser.add_argument("--datasets-dir", type=str, default=None)
    parser.add_argument("--output", type=str, default=None)
    parser.add_argument("--limit", type=int, default=None, help="Images per class (for a quick test run)")
    args = parser.parse_args()

    datasets_dir = Path(args.datasets_dir) if args.datasets_dir else find_datasets_dir(Path(__file__).parent)
    output_csv = Path(args.output) if args.output else datasets_dir.parent / "reports" / "landmarks.csv"

    print(f"Using datasets directory: {datasets_dir}")
    print(f"Building dataset -> {output_csv}\n")

    records, written = build_dataset(datasets_dir, output_csv, limit=args.limit)

    print(f"Processed {len(records)} images, wrote {written} rows to {output_csv}")


if __name__ == "__main__":
    main()
