"""
inspect_dataset.py

Inspects the REAL ASL Alphabet dataset and REAL WLASL dataset on disk.
Makes NO assumptions about folder structure - it walks the actual filesystem
and reports what it finds.

Usage:
    python preprocessing/inspect_dataset.py

Edit the two paths below ONLY if your dataset lives somewhere else.
"""

import os
import sys
import json
from collections import defaultdict
from pathlib import Path

# ---- EDIT THESE IF NEEDED --------------------------------------------
ASL_ROOT = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform\datasets\asl_alphabet\ASL_Alphabet_Dataset")
WLASL_ROOT = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform\datasets\wlasl")
# ------------------------------------------------------------------------

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
VIDEO_EXTS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}


def section(title):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def human_count(n):
    return f"{n:,}"


def walk_tree(root: Path, max_depth=3, max_entries_per_dir=10):
    """Print a bounded preview of the directory tree so huge datasets don't flood stdout."""
    root = Path(root)
    if not root.exists():
        print(f"  [MISSING] {root}")
        return

    def _walk(path: Path, depth):
        if depth > max_depth:
            return
        try:
            entries = sorted(path.iterdir())
        except PermissionError:
            print("  " * depth + "[permission denied]")
            return
        dirs = [e for e in entries if e.is_dir()]
        files = [e for e in entries if e.is_file()]
        for d in dirs[:max_entries_per_dir]:
            print("  " * depth + f"[DIR]  {d.name}/")
            _walk(d, depth + 1)
        if len(dirs) > max_entries_per_dir:
            print("  " * depth + f"... (+{len(dirs) - max_entries_per_dir} more dirs)")
        for f in files[:5]:
            print("  " * depth + f"[FILE] {f.name}")
        if len(files) > 5:
            print("  " * depth + f"... (+{len(files) - 5} more files)")

    _walk(root, 0)


def inspect_asl(root: Path):
    section("ASL ALPHABET DATASET")
    print(f"Root: {root}")

    if not root.exists():
        print(f"\n!! PATH DOES NOT EXIST: {root}")
        print("!! Fix the ASL_ROOT variable at the top of this script and re-run.")
        return {"error": "path_not_found", "path": str(root)}

    print("\n--- Directory tree preview (depth 3) ---")
    walk_tree(root, max_depth=3, max_entries_per_dir=8)

    # Find candidate "split" directories (train/test/val) at any depth up to 2
    print("\n--- Scanning for class folders and image counts ---")
    report = {"splits": {}, "total_images": 0, "formats": defaultdict(int)}

    # Heuristic: look for directories that directly contain class subfolders
    # (a class folder = a folder whose children are mostly image files)
    def is_class_dir(d: Path):
        try:
            children = list(d.iterdir())
        except PermissionError:
            return False
        if not children:
            return False
        img_children = [c for c in children if c.is_file() and c.suffix.lower() in IMAGE_EXTS]
        return len(img_children) > 0 and len(img_children) >= 0.5 * len(children)

    # search top 2 levels for dirs whose subdirs are class dirs
    candidates = []
    for depth1 in [root] + [p for p in root.iterdir() if p.is_dir()]:
        try:
            subdirs = [p for p in depth1.iterdir() if p.is_dir()]
        except (PermissionError, NotADirectoryError):
            continue
        class_like = [d for d in subdirs if is_class_dir(d)]
        if class_like:
            candidates.append((depth1, class_like))

    if not candidates:
        print("Could not auto-detect a class-folder structure "
              "(expected e.g. train/A/, train/B/... with images inside).")
        print("Dumping raw tree above - please check it manually and tell me what you see.")
        return report

    for split_dir, class_dirs in candidates:
        split_name = split_dir.name if split_dir != root else "(root)"
        class_counts = {}
        for cdir in sorted(class_dirs):
            imgs = [f for f in cdir.iterdir() if f.is_file() and f.suffix.lower() in IMAGE_EXTS]
            class_counts[cdir.name] = len(imgs)
            report["total_images"] += len(imgs)
            for f in imgs[:1]:
                pass
            exts = set(f.suffix.lower() for f in imgs)
            for e in exts:
                report["formats"][e] += 1

        report["splits"][split_name] = {
            "num_classes": len(class_counts),
            "class_counts": class_counts,
        }
        print(f"\nSplit: {split_name}")
        print(f"  Classes found: {len(class_counts)}")
        counts = list(class_counts.values())
        if counts:
            print(f"  Images per class: min={min(counts)}, max={max(counts)}, "
                  f"avg={sum(counts)/len(counts):.1f}")
        print(f"  Class names: {sorted(class_counts.keys())}")

    print(f"\nTOTAL IMAGES FOUND: {human_count(report['total_images'])}")
    print(f"Formats seen: {dict(report['formats'])}")

    return report


def inspect_wlasl(root: Path):
    section("WLASL DATASET")
    print(f"Root: {root}")

    if not root.exists():
        print(f"\n!! PATH DOES NOT EXIST: {root}")
        print("!! Fix the WLASL_ROOT variable at the top of this script and re-run.")
        return {"error": "path_not_found", "path": str(root)}

    print("\n--- Directory tree preview (depth 2) ---")
    walk_tree(root, max_depth=2, max_entries_per_dir=15)

    report = {"video_count": 0, "formats": defaultdict(int), "json_files": []}

    # Find all video files (recursive, but capped for huge datasets)
    print("\n--- Scanning for video files (this may take a moment on large datasets) ---")
    video_count = 0
    for dirpath, dirnames, filenames in os.walk(root):
        for fn in filenames:
            ext = Path(fn).suffix.lower()
            if ext in VIDEO_EXTS:
                video_count += 1
                report["formats"][ext] += 1
    report["video_count"] = video_count
    print(f"Total video files found: {human_count(video_count)}")
    print(f"Video formats: {dict(report['formats'])}")

    # Find JSON / metadata files (these usually hold the gloss/class labels)
    print("\n--- Scanning for metadata/annotation files (.json, .csv, .txt) ---")
    meta_files = []
    for dirpath, dirnames, filenames in os.walk(root):
        for fn in filenames:
            if Path(fn).suffix.lower() in {".json", ".csv", ".txt"}:
                meta_files.append(str(Path(dirpath) / fn))
    report["json_files"] = meta_files
    print(f"Found {len(meta_files)} metadata file(s):")
    for m in meta_files[:20]:
        print(f"  {m}")
    if len(meta_files) > 20:
        print(f"  ... (+{len(meta_files) - 20} more)")

    # If a WLASL_v0.json-style file exists, peek at its structure
    for m in meta_files:
        if m.lower().endswith(".json"):
            try:
                with open(m, "r", encoding="utf-8") as f:
                    data = json.load(f)
                print(f"\n--- Peek into {m} ---")
                if isinstance(data, list):
                    print(f"Top-level type: list, length={len(data)}")
                    print(f"First entry sample:\n{json.dumps(data[0], indent=2)[:800]}")
                elif isinstance(data, dict):
                    print(f"Top-level type: dict, keys={list(data.keys())[:20]}")
                break  # just peek at the first one found; rerun manually for others
            except Exception as e:
                print(f"  Could not parse {m} as JSON: {e}")

    return report


def main():
    all_report = {}
    all_report["asl"] = inspect_asl(ASL_ROOT)
    all_report["wlasl"] = inspect_wlasl(WLASL_ROOT)

    section("SUMMARY")
    print(json.dumps(
        {
            "asl_total_images": all_report["asl"].get("total_images"),
            "asl_splits": list(all_report["asl"].get("splits", {}).keys()),
            "wlasl_video_count": all_report["wlasl"].get("video_count"),
            "wlasl_metadata_files": len(all_report["wlasl"].get("json_files", [])),
        },
        indent=2
    ))

    # Save full report to disk for later reference
    out_path = Path("preprocessing") / "dataset_inspection_report.json"
    try:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(all_report, f, indent=2, default=str)
        print(f"\nFull report saved to: {out_path.resolve()}")
    except Exception as e:
        print(f"\nCould not save report file: {e}")


if __name__ == "__main__":
    main()
