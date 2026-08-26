"""
generate_wlasl_reference_videos.py

Copies ONE real training video per deployable WLASL gloss (from the
actual dataset, chosen deterministically - not random internet content)
into public/signs/wlasl/<gloss>/reference.mp4, and writes
metadata/wlasl_words.json for the frontend.

Only covers the 14 classes that tested SOLID (deployable_classes.json)
- matches what the Practice UI will actually expose.

Usage:
    py -3.13 preprocessing\\generate_wlasl_reference_videos.py
"""

import csv
import json
import shutil
from pathlib import Path

PROJECT_ROOT = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform2")
TRAIN_MANIFEST = PROJECT_ROOT / "processed" / "wlasl" / "train_manifest.csv"
DEPLOYABLE_PATH = PROJECT_ROOT / "processed" / "wlasl" / "deployable_classes.json"
PUBLIC_SIGNS_DIR = PROJECT_ROOT / "public" / "signs" / "wlasl"
METADATA_DIR = PROJECT_ROOT / "metadata"


def main():
    if not DEPLOYABLE_PATH.exists():
        print(f"!! {DEPLOYABLE_PATH} not found. Run select_deployable_classes.py first.")
        return

    with open(DEPLOYABLE_PATH, "r", encoding="utf-8") as f:
        deployable = json.load(f)["deployable_classes"]

    with open(TRAIN_MANIFEST, "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    PUBLIC_SIGNS_DIR.mkdir(parents=True, exist_ok=True)
    METADATA_DIR.mkdir(parents=True, exist_ok=True)

    words_metadata = {}
    for gloss in sorted(deployable):
        candidates = sorted([r for r in rows if r["gloss"] == gloss], key=lambda r: r["video_id"])
        if not candidates:
            print(f"  !! No training video found for deployable gloss '{gloss}' - skipping")
            continue

        src = Path(candidates[0]["video_path"])
        if not src.exists():
            print(f"  !! Source video missing on disk for '{gloss}': {src}")
            continue

        out_dir = PUBLIC_SIGNS_DIR / gloss
        out_dir.mkdir(parents=True, exist_ok=True)
        dest = out_dir / "reference.mp4"
        shutil.copy2(src, dest)

        words_metadata[gloss] = {
            "gloss": gloss,
            "dataset": "WLASL",
            "reference_video": f"/signs/wlasl/{gloss}/reference.mp4",
            "source_video_id": candidates[0]["video_id"],
        }
        print(f"  {gloss:15s} <- {src.name}")

    out_path = METADATA_DIR / "wlasl_words.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(words_metadata, f, indent=2)

    print(f"\nDone. {len(words_metadata)} reference videos written under {PUBLIC_SIGNS_DIR}")
    print(f"Metadata written to {out_path}")
    print("All reference clips are real dataset videos - none synthetic or from the internet.")


if __name__ == "__main__":
    main()
