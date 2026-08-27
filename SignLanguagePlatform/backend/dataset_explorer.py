"""
dataset_explorer.py
====================

Standalone dataset parsing / statistics script for the Kaggle
"grassknoted/asl-alphabet" dataset (used alongside WLASL for the
word-level video signs).

What it does:
  1. Sets the Kaggle API token env vars dynamically from either:
       - KAGGLE_USERNAME / KAGGLE_KEY environment variables, or
       - a local kaggle.json (path given via --kaggle-json), or
       - an interactive prompt (last resort, local runs only)
  2. Downloads / locates the dataset via `kagglehub`
  3. Walks the dataset directory tree, counting:
       - total number of classes (folders)
       - total number of images
       - per-class image counts
       - largest / smallest class by image count
  4. Exports the per-class statistics to a CSV file

Usage:
    cd backend
    python dataset_explorer.py
    python dataset_explorer.py --kaggle-json /path/to/kaggle.json
    python dataset_explorer.py --output ../captures/asl_alphabet_stats.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys
from collections import defaultdict
from typing import Dict, Optional

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp"}
DATASET_SLUG = "grassknoted/asl-alphabet"


def configure_kaggle_credentials(kaggle_json_path: Optional[str] = None) -> None:
    """
    Dynamically inject the Kaggle API token into the environment so
    `kagglehub` / the Kaggle API can authenticate, without requiring a
    pre-existing ~/.kaggle/kaggle.json on every machine.

    Resolution order:
      1. Already-set KAGGLE_USERNAME / KAGGLE_KEY env vars -> use as-is
      2. --kaggle-json path pointing at a kaggle.json file -> load from it
      3. ./kaggle.json in the current working directory -> load from it
      4. Interactive prompt (only if running in a TTY)
    """
    if os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_KEY"):
        print("[auth] Using KAGGLE_USERNAME / KAGGLE_KEY already present in environment.")
        return

    candidate_paths = []
    if kaggle_json_path:
        candidate_paths.append(kaggle_json_path)
    candidate_paths.append(os.path.join(os.getcwd(), "kaggle.json"))
    candidate_paths.append(os.path.expanduser("~/.kaggle/kaggle.json"))

    for path in candidate_paths:
        if path and os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                creds = json.load(f)
            os.environ["KAGGLE_USERNAME"] = creds["username"]
            os.environ["KAGGLE_KEY"] = creds["key"]
            print(f"[auth] Loaded Kaggle credentials from {path}")
            return

    if sys.stdin.isatty():
        print("[auth] No Kaggle credentials found in env or kaggle.json.")
        username = input("Enter your Kaggle username: ").strip()
        key = input("Enter your Kaggle API key: ").strip()
        os.environ["KAGGLE_USERNAME"] = username
        os.environ["KAGGLE_KEY"] = key
        print("[auth] Kaggle credentials set for this session.")
        return

    raise RuntimeError(
        "No Kaggle credentials available. Set KAGGLE_USERNAME / KAGGLE_KEY "
        "env vars, pass --kaggle-json, or place a kaggle.json in the "
        "current directory. See https://www.kaggle.com/docs/api for how "
        "to generate an API token."
    )


def download_dataset() -> str:
    """Download (or reuse cached) ASL Alphabet dataset via kagglehub. Returns local path."""
    import kagglehub  # imported lazily so the rest of the script works without it installed

    print(f"[download] Fetching dataset '{DATASET_SLUG}' via kagglehub ...")
    dataset_path = kagglehub.dataset_download(DATASET_SLUG)
    print(f"[download] Dataset available at: {dataset_path}")
    return dataset_path


def find_class_root(dataset_path: str) -> str:
    """
    The Kaggle ASL Alphabet dataset nests images as:
        asl_alphabet_train/asl_alphabet_train/<CLASS>/<image>.jpg
    This helper walks down until it finds a directory whose immediate
    children are themselves directories containing image files
    (i.e. the true class-folder root), so the script is resilient to
    minor path layout differences between dataset versions.
    """
    for root, dirs, files in os.walk(dataset_path):
        if not dirs:
            continue
        # Heuristic: this looks like the class root if most subdirectories
        # directly contain image files.
        sample_dirs = dirs[:5]
        hits = 0
        for d in sample_dirs:
            sub = os.path.join(root, d)
            try:
                sub_files = os.listdir(sub)
            except OSError:
                continue
            if any(os.path.splitext(f)[1].lower() in IMAGE_EXTENSIONS for f in sub_files):
                hits += 1
        if hits >= max(1, len(sample_dirs) // 2):
            return root
    return dataset_path


def compute_class_statistics(class_root: str) -> Dict[str, int]:
    """Return {class_name: image_count} for every class folder under class_root."""
    stats: Dict[str, int] = {}
    class_dirs = sorted(
        d for d in os.listdir(class_root) if os.path.isdir(os.path.join(class_root, d))
    )

    for class_name in class_dirs:
        class_dir = os.path.join(class_root, class_name)
        count = 0
        for _, _, files in os.walk(class_dir):
            count += sum(1 for f in files if os.path.splitext(f)[1].lower() in IMAGE_EXTENSIONS)
        stats[class_name] = count

    return stats


def export_statistics_csv(stats: Dict[str, int], output_path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(output_path)) or ".", exist_ok=True)

    total_images = sum(stats.values())
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["class_label", "image_count", "percentage_of_total"])
        for class_name, count in sorted(stats.items(), key=lambda kv: kv[1], reverse=True):
            pct = (count / total_images * 100) if total_images else 0.0
            writer.writerow([class_name, count, f"{pct:.2f}%"])

    print(f"[export] Wrote per-class statistics CSV -> {output_path}")


def print_summary(stats: Dict[str, int]) -> None:
    if not stats:
        print("No classes found - dataset directory structure may be unexpected.")
        return

    total_classes = len(stats)
    total_images = sum(stats.values())
    largest_class = max(stats.items(), key=lambda kv: kv[1])
    smallest_class = min(stats.items(), key=lambda kv: kv[1])
    avg_images = total_images / total_classes if total_classes else 0

    print("\n" + "=" * 60)
    print("ASL ALPHABET DATASET SUMMARY")
    print("=" * 60)
    print(f"Total classes        : {total_classes}")
    print(f"Total images         : {total_images}")
    print(f"Average images/class : {avg_images:.1f}")
    print(f"Largest class        : {largest_class[0]} ({largest_class[1]} images)")
    print(f"Smallest class       : {smallest_class[0]} ({smallest_class[1]} images)")
    print("=" * 60)


def main() -> None:
    parser = argparse.ArgumentParser(description="Explore the Kaggle ASL Alphabet dataset")
    parser.add_argument(
        "--kaggle-json",
        type=str,
        default=None,
        help="Path to a kaggle.json credentials file (optional)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=os.path.join("..", "captures", "asl_alphabet_class_stats.csv"),
        help="Output CSV path for per-class statistics",
    )
    args = parser.parse_args()

    configure_kaggle_credentials(args.kaggle_json)
    dataset_path = download_dataset()
    class_root = find_class_root(dataset_path)

    print(f"[scan] Using class root: {class_root}")
    stats = compute_class_statistics(class_root)

    print_summary(stats)
    export_statistics_csv(stats, args.output)


if __name__ == "__main__":
    main()
