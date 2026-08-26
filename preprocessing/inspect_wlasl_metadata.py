"""
inspect_wlasl_metadata.py

Properly inspects the REAL WLASL dataset metadata (WLASL_v0.3.json - the
master gloss<->video annotation file), cross-references it against the
actual video files on disk, and reports what's really usable.

Does NOT assume anything - if WLASL_v0.3.json has a different structure
than expected, this will print what it actually finds instead of
silently guessing.

Usage:
    python preprocessing\\inspect_wlasl_metadata.py
"""

import json
from pathlib import Path
from collections import defaultdict

# ---- PATHS ---------------------------------------------------------------
WLASL_ROOT = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform2\datasets\wlasl")
VIDEOS_DIR = WLASL_ROOT / "videos"
MASTER_ANNOTATIONS = WLASL_ROOT / "WLASL_v0.3.json"
CLASS_LIST_FILE = WLASL_ROOT / "wlasl_class_list.txt"
MISSING_FILE = WLASL_ROOT / "missing.txt"
NSLT_100_FILE = WLASL_ROOT / "nslt_100.json"

OUT_REPORT = WLASL_ROOT.parent.parent / "processed" / "wlasl_inspection_report.json"
# ---------------------------------------------------------------------------


def section(title):
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def main():
    if not MASTER_ANNOTATIONS.exists():
        print(f"!! {MASTER_ANNOTATIONS} not found.")
        return

    section("MASTER ANNOTATIONS: WLASL_v0.3.json")
    with open(MASTER_ANNOTATIONS, "r", encoding="utf-8") as f:
        data = json.load(f)

    print(f"Top-level type: {type(data).__name__}, entries: {len(data)}")
    print(f"\nFirst entry structure:")
    print(json.dumps(data[0], indent=2)[:1200])

    # Real WLASL format: list of {"gloss": str, "instances": [ {video_id, split, bbox, fps, ...} ]}
    total_glosses = len(data)
    total_instances = sum(len(entry.get("instances", [])) for entry in data)
    print(f"\nTotal glosses (classes): {total_glosses}")
    print(f"Total video instances across all glosses: {total_instances}")

    # Inspect one instance closely
    if data[0].get("instances"):
        print(f"\nFirst instance fields: {list(data[0]['instances'][0].keys())}")
        print(json.dumps(data[0]["instances"][0], indent=2))

    # Split distribution (train/val/test) as declared in metadata
    split_counts = defaultdict(int)
    for entry in data:
        for inst in entry.get("instances", []):
            split_counts[inst.get("split", "unknown")] += 1
    print(f"\nDeclared split distribution (from metadata, before checking disk):")
    for split, count in sorted(split_counts.items()):
        print(f"  {split}: {count}")

    section("CROSS-CHECK: WHICH VIDEOS ACTUALLY EXIST ON DISK")
    if not VIDEOS_DIR.exists():
        print(f"!! {VIDEOS_DIR} not found.")
        return

    existing_video_ids = {f.stem for f in VIDEOS_DIR.iterdir() if f.suffix.lower() == ".mp4"}
    print(f"Video files physically present in videos/: {len(existing_video_ids)}")

    referenced_ids = set()
    for entry in data:
        for inst in entry.get("instances", []):
            referenced_ids.add(inst.get("video_id"))

    present_and_referenced = existing_video_ids & referenced_ids
    referenced_but_missing = referenced_ids - existing_video_ids
    present_but_unreferenced = existing_video_ids - referenced_ids

    print(f"Referenced in metadata: {len(referenced_ids)}")
    print(f"Present on disk AND referenced (usable): {len(present_and_referenced)}")
    print(f"Referenced but MISSING from disk: {len(referenced_but_missing)}")
    print(f"Present on disk but not referenced by any gloss: {len(present_but_unreferenced)}")

    if MISSING_FILE.exists():
        with open(MISSING_FILE, "r", encoding="utf-8") as f:
            missing_list = [line.strip() for line in f if line.strip()]
        print(f"\nmissing.txt lists {len(missing_list)} known-missing video ids "
              f"(matches referenced-but-missing count above: "
              f"{'YES' if len(missing_list) == len(referenced_but_missing) else 'NO - worth double-checking'})")

    section("USABLE CLASSES (glosses with at least 1 real, present video)")
    usable_per_gloss = {}
    for entry in data:
        gloss = entry["gloss"]
        usable = [
            inst for inst in entry.get("instances", [])
            if inst.get("video_id") in existing_video_ids
        ]
        if usable:
            usable_per_gloss[gloss] = len(usable)

    print(f"Glosses with >=1 usable video: {len(usable_per_gloss)} / {total_glosses}")
    counts = sorted(usable_per_gloss.values())
    if counts:
        print(f"Usable videos per gloss: min={counts[0]}, max={counts[-1]}, "
              f"median={counts[len(counts)//2]}")

    # Show the top 20 most common glosses by usable video count (good candidates
    # for a practical CPU-trainable subset, similar to the standard WLASL100 benchmark)
    top20 = sorted(usable_per_gloss.items(), key=lambda x: -x[1])[:20]
    print(f"\nTop 20 glosses by usable video count:")
    for gloss, count in top20:
        print(f"  {gloss:20s} {count} videos")

    section("wlasl_class_list.txt")
    if CLASS_LIST_FILE.exists():
        with open(CLASS_LIST_FILE, "r", encoding="utf-8") as f:
            lines = [l.strip() for l in f if l.strip()]
        print(f"{len(lines)} lines. First 10:")
        for l in lines[:10]:
            print(f"  {l}")
    else:
        print("Not found.")

    section("nslt_100.json (standard 100-class benchmark subset, if present)")
    if NSLT_100_FILE.exists():
        with open(NSLT_100_FILE, "r", encoding="utf-8") as f:
            nslt100 = json.load(f)
        print(f"Type: {type(nslt100).__name__}, entries: {len(nslt100)}")
        first_key = next(iter(nslt100))
        print(f"Example entry (key='{first_key}'):")
        print(json.dumps(nslt100[first_key], indent=2)[:500])
    else:
        print("Not found.")

    # Save full report
    OUT_REPORT.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "total_glosses": total_glosses,
        "total_instances_declared": total_instances,
        "videos_present_on_disk": len(existing_video_ids),
        "referenced_in_metadata": len(referenced_ids),
        "usable_present_and_referenced": len(present_and_referenced),
        "referenced_but_missing": len(referenced_but_missing),
        "glosses_with_usable_video": len(usable_per_gloss),
        "usable_videos_per_gloss": usable_per_gloss,
        "split_distribution_declared": dict(split_counts),
    }
    with open(OUT_REPORT, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    section("SUMMARY")
    print(f"Real usable dataset: {len(usable_per_gloss)} glosses, "
          f"{len(present_and_referenced)} total usable video clips")
    print(f"Full report saved to: {OUT_REPORT}")


if __name__ == "__main__":
    main()
