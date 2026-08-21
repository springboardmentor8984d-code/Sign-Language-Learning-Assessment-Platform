"""
dataset_explorer.py
--------------------
Analyzes the ASL dataset: classes, images/class, largest/smallest
class, CSV export. No hardcoded paths.
"""

import argparse
import csv
from pathlib import Path

from dataset_utils import IMAGE_EXTENSIONS, find_datasets_dir, list_class_dirs, clean_label


def analyze_dataset(datasets_dir: Path):
    class_root, class_dirs = list_class_dirs(datasets_dir)
    class_counts = {}
    for class_dir in class_dirs:
        count = sum(1 for f in class_dir.iterdir() if f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS)
        class_counts[clean_label(class_dir.name)] = count
    return class_root, class_counts


def export_csv(class_counts: dict, output_path: Path, largest, smallest):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["class_name", "image_count"])
        for name in sorted(class_counts.keys(), key=str.lower):
            writer.writerow([name, class_counts[name]])
        writer.writerow([])
        writer.writerow(["total_classes", len(class_counts)])
        writer.writerow(["total_images", sum(class_counts.values())])
        writer.writerow(["largest_class", f"{largest[0]} ({largest[1]} images)"])
        writer.writerow(["smallest_class", f"{smallest[0]} ({smallest[1]} images)"])
    print(f"CSV report written -> {output_path}")


def main():
    parser = argparse.ArgumentParser(description="Analyze the ASL Alphabet dataset.")
    parser.add_argument("--datasets-dir", type=str, default=None)
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    datasets_dir = Path(args.datasets_dir) if args.datasets_dir else find_datasets_dir(Path(__file__).parent)
    print(f"Using datasets directory: {datasets_dir}\n")

    class_root, class_counts = analyze_dataset(datasets_dir)
    print(f"Dataset root used: {class_root}\n")

    print("Images per class:")
    for name in sorted(class_counts.keys(), key=str.lower):
        print(f"  {name:<15} -> {class_counts[name]:>6} images")

    total_classes = len(class_counts)
    total_images = sum(class_counts.values())
    largest = max(class_counts.items(), key=lambda kv: kv[1])
    smallest = min(class_counts.items(), key=lambda kv: kv[1])

    print("\nSummary:")
    print(f"  Total classes  : {total_classes}")
    print(f"  Total images   : {total_images}")
    print(f"  Largest class  : {largest[0]} ({largest[1]} images)")
    print(f"  Smallest class : {smallest[0]} ({smallest[1]} images)")

    output_path = Path(args.output) if args.output else datasets_dir.parent / "reports" / "dataset_report.csv"
    export_csv(class_counts, output_path, largest, smallest)


if __name__ == "__main__":
    main()
