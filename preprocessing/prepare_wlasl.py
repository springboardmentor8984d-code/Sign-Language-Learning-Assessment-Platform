"""
prepare_wlasl.py

Selects the top 20 WLASL glosses by REAL usable video count (present on
disk, per inspect_wlasl_metadata.py) and builds a train/val/test manifest.

Does NOT trust the original "split" field blindly - that split was
assigned assuming ALL 21,083 referenced videos existed. Since ~43% are
actually missing, some classes could end up with 0 usable val/test
videos if we just filtered the official split. Instead we do our own
stratified per-class split over only the videos we actually have,
similar to what we did for the ASL alphabet test set (Phase 2).

Does NOT move/copy/modify the original video files - only records paths.

Usage:
    python preprocessing\\prepare_wlasl.py
"""

import json
import csv
import random
from pathlib import Path

# ---- PATHS ---------------------------------------------------------------
PROJECT_ROOT = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform2")
WLASL_ROOT = PROJECT_ROOT / "datasets" / "wlasl"
VIDEOS_DIR = WLASL_ROOT / "videos"
MASTER_ANNOTATIONS = WLASL_ROOT / "WLASL_v0.3.json"
PROCESSED_DIR = PROJECT_ROOT / "processed" / "wlasl"
# ---------------------------------------------------------------------------

TOP_N_CLASSES = 20
VAL_FRACTION = 0.15
TEST_FRACTION = 0.15
SEED = 42


def main():
    random.seed(SEED)

    if not MASTER_ANNOTATIONS.exists():
        print(f"!! {MASTER_ANNOTATIONS} not found.")
        return
    if not VIDEOS_DIR.exists():
        print(f"!! {VIDEOS_DIR} not found.")
        return

    with open(MASTER_ANNOTATIONS, "r", encoding="utf-8") as f:
        data = json.load(f)

    existing_video_ids = {f.stem for f in VIDEOS_DIR.iterdir() if f.suffix.lower() == ".mp4"}
    print(f"Real video files on disk: {len(existing_video_ids)}")

    # Usable instances per gloss (present on disk)
    gloss_to_usable = {}
    for entry in data:
        gloss = entry["gloss"]
        usable = [
            inst for inst in entry.get("instances", [])
            if inst.get("video_id") in existing_video_ids
        ]
        if usable:
            gloss_to_usable[gloss] = usable

    ranked = sorted(gloss_to_usable.items(), key=lambda kv: -len(kv[1]))
    selected = ranked[:TOP_N_CLASSES]
    class_names = sorted([g for g, _ in selected])  # alphabetical, like ASL class_names.json

    print(f"\nSelected {len(selected)} classes (top {TOP_N_CLASSES} by real usable video count):")
    for gloss in class_names:
        print(f"  {gloss:15s} {len(gloss_to_usable[gloss])} usable videos")

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    train_rows, val_rows, test_rows = [], [], []
    per_class_stats = {}

    for gloss in class_names:
        instances = gloss_to_usable[gloss]
        random.shuffle(instances)
        n = len(instances)

        n_val = max(1, round(n * VAL_FRACTION))
        n_test = max(1, round(n * TEST_FRACTION))
        n_train = n - n_val - n_test
        if n_train < 1:
            # extremely small class - guarantee at least 1 train example
            n_train = 1
            n_val = max(0, (n - n_train) // 2)
            n_test = n - n_train - n_val

        val_insts = instances[:n_val]
        test_insts = instances[n_val:n_val + n_test]
        train_insts = instances[n_val + n_test:]

        def to_row(inst):
            video_path = VIDEOS_DIR / f"{inst['video_id']}.mp4"
            return {
                "video_path": str(video_path),
                "video_id": inst["video_id"],
                "gloss": gloss,
                "bbox": json.dumps(inst.get("bbox")),
                "fps": inst.get("fps"),
                "frame_start": inst.get("frame_start"),
                "frame_end": inst.get("frame_end"),
            }

        for inst in train_insts:
            train_rows.append(to_row(inst))
        for inst in val_insts:
            val_rows.append(to_row(inst))
        for inst in test_insts:
            test_rows.append(to_row(inst))

        per_class_stats[gloss] = {
            "total_usable": n,
            "train": len(train_insts),
            "val": len(val_insts),
            "test": len(test_insts),
        }

    train_csv = PROCESSED_DIR / "train_manifest.csv"
    val_csv = PROCESSED_DIR / "val_manifest.csv"
    test_csv = PROCESSED_DIR / "test_manifest.csv"
    fieldnames = ["video_path", "video_id", "gloss", "bbox", "fps", "frame_start", "frame_end"]

    for path, rows in [(train_csv, train_rows), (val_csv, val_rows), (test_csv, test_rows)]:
        with open(path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(rows)

    class_names_path = PROCESSED_DIR / "class_names.json"
    with open(class_names_path, "w", encoding="utf-8") as f:
        json.dump(class_names, f, indent=2)

    stats_path = PROCESSED_DIR / "prep_stats.json"
    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump({
            "top_n_classes": TOP_N_CLASSES,
            "val_fraction": VAL_FRACTION,
            "test_fraction": TEST_FRACTION,
            "seed": SEED,
            "total_train": len(train_rows),
            "total_val": len(val_rows),
            "total_test": len(test_rows),
            "per_class": per_class_stats,
        }, f, indent=2)

    print("\n" + "=" * 60)
    print("DONE")
    print("=" * 60)
    print(f"Classes: {len(class_names)}")
    print(f"Train videos: {len(train_rows)}")
    print(f"Val videos:   {len(val_rows)}")
    print(f"Test videos:  {len(test_rows)}")
    print(f"\nPer-class breakdown:")
    for gloss, s in per_class_stats.items():
        print(f"  {gloss:15s} total={s['total_usable']:3d}  "
              f"train={s['train']:2d}  val={s['val']:2d}  test={s['test']:2d}")
    print(f"\nWritten:")
    print(f"  {train_csv}")
    print(f"  {val_csv}")
    print(f"  {test_csv}")
    print(f"  {class_names_path}")
    print(f"  {stats_path}")
    print("\nOriginal video files were NOT moved or modified - only paths were recorded.")


if __name__ == "__main__":
    main()
