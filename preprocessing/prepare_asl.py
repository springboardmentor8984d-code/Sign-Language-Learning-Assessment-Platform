"""
prepare_asl.py

Builds a balanced train/val MANIFEST from the REAL ASL Alphabet training data.
Does NOT move, copy, or modify the original dataset images - it only writes
a CSV listing (filepath,label) into processed/asl/.

Confirmed real structure (from inspect_dataset.py output on this machine):
  ASL_Alphabet_Dataset/
    asl_alphabet_train/
      A/ *.jpg
      B/ *.jpg
      ...
      del/ *.jpg
      nothing/ *.jpg
      space/ *.jpg
    asl_alphabet_test/        (flat, only 28 files - used later as a sanity spot-check, not real eval)

Usage:
    python preprocessing/prepare_asl.py
"""

import csv
import json
import random
from pathlib import Path
from collections import defaultdict

# ---- EDIT ONLY IF YOUR PATHS DIFFER ------------------------------------
ASL_ROOT = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform\datasets\asl_alphabet\ASL_Alphabet_Dataset")
TRAIN_DIR = ASL_ROOT / "asl_alphabet_train"
TEST_DIR = ASL_ROOT / "asl_alphabet_test"
PROCESSED_DIR = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform\processed\asl")
# -------------------------------------------------------------------------

MAX_PER_CLASS = 3000   # cap so all 29 classes are balanced (smallest real class has 3030)
VAL_SPLIT = 0.10        # 10% held out for validation
SEED = 42
IMAGE_EXTS = {".jpg", ".jpeg", ".png"}


def main():
    random.seed(SEED)

    if not TRAIN_DIR.exists():
        print(f"!! TRAIN_DIR does not exist: {TRAIN_DIR}")
        print("!! Check the path and re-run.")
        return

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    class_dirs = sorted([d for d in TRAIN_DIR.iterdir() if d.is_dir()])
    class_names = [d.name for d in class_dirs]
    print(f"Found {len(class_names)} classes: {class_names}")

    train_rows = []
    val_rows = []
    stats = {}

    for cdir in class_dirs:
        label = cdir.name
        images = [f for f in cdir.iterdir() if f.is_file() and f.suffix.lower() in IMAGE_EXTS]
        total_available = len(images)

        random.shuffle(images)
        selected = images[:MAX_PER_CLASS]

        n_val = max(1, int(len(selected) * VAL_SPLIT))
        val_imgs = selected[:n_val]
        train_imgs = selected[n_val:]

        for f in train_imgs:
            train_rows.append((str(f), label))
        for f in val_imgs:
            val_rows.append((str(f), label))

        stats[label] = {
            "available": total_available,
            "selected": len(selected),
            "train": len(train_imgs),
            "val": len(val_imgs),
        }
        print(f"  {label:8s}  available={total_available:6d}  "
              f"selected={len(selected):5d}  train={len(train_imgs):5d}  val={len(val_imgs):4d}")

    random.shuffle(train_rows)
    random.shuffle(val_rows)

    # Write manifests
    train_csv = PROCESSED_DIR / "train_manifest.csv"
    val_csv = PROCESSED_DIR / "val_manifest.csv"

    with open(train_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["filepath", "label"])
        w.writerows(train_rows)

    with open(val_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["filepath", "label"])
        w.writerows(val_rows)

    # Write class names (order = label index order used everywhere downstream)
    class_names_path = PROCESSED_DIR / "class_names.json"
    with open(class_names_path, "w", encoding="utf-8") as f:
        json.dump(class_names, f, indent=2)

    # Write stats
    stats_path = PROCESSED_DIR / "prep_stats.json"
    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump({
            "max_per_class": MAX_PER_CLASS,
            "val_split": VAL_SPLIT,
            "seed": SEED,
            "total_train_rows": len(train_rows),
            "total_val_rows": len(val_rows),
            "per_class": stats,
        }, f, indent=2)

    print("\n" + "=" * 60)
    print("DONE")
    print("=" * 60)
    print(f"Total train images: {len(train_rows)}")
    print(f"Total val images:   {len(val_rows)}")
    print(f"Classes:            {len(class_names)}")
    print(f"\nWritten:")
    print(f"  {train_csv}")
    print(f"  {val_csv}")
    print(f"  {class_names_path}")
    print(f"  {stats_path}")
    print("\nOriginal dataset was NOT modified - only file paths were recorded.")


if __name__ == "__main__":
    main()
