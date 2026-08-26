"""
generate_reference_images.py

Builds real, curated reference images for the Learn UI from the ACTUAL
ASL Alphabet dataset. No internet images, nothing synthetic.

Strategy:
  - Prefer the official asl_alphabet_test/<LETTER>_test.jpg image as the
    reference (clean, one per class, already proven 28/28 correct by the
    trained model in evaluate_asl.py).
  - For any class missing from the test folder (e.g. "del"), fall back to
    a real image from asl_alphabet_train/<CLASS>/ instead (first image,
    deterministic - not random internet content).

Output:
  public/signs/asl/<CLASS>/reference.jpg   (copy of a real dataset image)
  metadata/signs.json

Usage:
    python preprocessing\\generate_reference_images.py
"""

import json
import shutil
from pathlib import Path

# ---- PATHS ---------------------------------------------------------------
PROJECT_ROOT = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform")
ASL_ROOT = PROJECT_ROOT / "datasets" / "asl_alphabet" / "ASL_Alphabet_Dataset"
TRAIN_DIR = ASL_ROOT / "asl_alphabet_train"
TEST_DIR = ASL_ROOT / "asl_alphabet_test"
CLASS_NAMES_PATH = PROJECT_ROOT / "processed" / "asl" / "class_names.json"

PUBLIC_SIGNS_DIR = PROJECT_ROOT / "public" / "signs" / "asl"
METADATA_DIR = PROJECT_ROOT / "metadata"
# ---------------------------------------------------------------------------

ALPHABET_LETTERS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ")


def find_test_image(label):
    """Look for <LABEL>_test.jpg / .jpeg / .png in the official test folder."""
    for ext in (".jpg", ".jpeg", ".png"):
        candidate = TEST_DIR / f"{label}_test{ext}"
        if candidate.exists():
            return candidate
    return None


def find_train_fallback(label):
    """Deterministic fallback: first image (sorted) from the real train folder."""
    class_dir = TRAIN_DIR / label
    if not class_dir.exists():
        return None
    images = sorted(
        [f for f in class_dir.iterdir() if f.is_file() and f.suffix.lower() in {".jpg", ".jpeg", ".png"}]
    )
    return images[0] if images else None


def main():
    if not CLASS_NAMES_PATH.exists():
        print(f"!! {CLASS_NAMES_PATH} not found. Run prepare_asl.py first.")
        return

    with open(CLASS_NAMES_PATH, "r", encoding="utf-8") as f:
        class_names = json.load(f)

    PUBLIC_SIGNS_DIR.mkdir(parents=True, exist_ok=True)
    METADATA_DIR.mkdir(parents=True, exist_ok=True)

    signs_metadata = {}
    source_summary = {"from_test_folder": 0, "from_train_fallback": 0, "missing": 0}

    for label in sorted(class_names):
        src = find_test_image(label)
        source = "test_folder"
        if src is None:
            src = find_train_fallback(label)
            source = "train_fallback"

        if src is None:
            print(f"  !! No real image found for class '{label}' - skipping.")
            source_summary["missing"] += 1
            continue

        class_out_dir = PUBLIC_SIGNS_DIR / label
        class_out_dir.mkdir(parents=True, exist_ok=True)
        dest = class_out_dir / "reference.jpg"

        shutil.copy2(src, dest)

        if source == "test_folder":
            source_summary["from_test_folder"] += 1
        else:
            source_summary["from_train_fallback"] += 1

        sign_type = "alphabet" if label in ALPHABET_LETTERS else "control"

        signs_metadata[label] = {
            "name": label,
            "dataset": "ASL",
            "type": sign_type,
            "reference_image": f"/signs/asl/{label}/reference.jpg",
            "source_file": src.name,
            "source": source,
        }

        print(f"  {label:8s}  <- {src.name:20s} ({source})")

    metadata_path = METADATA_DIR / "signs.json"
    with open(metadata_path, "w", encoding="utf-8") as f:
        json.dump(signs_metadata, f, indent=2)

    print("\n" + "=" * 60)
    print("DONE")
    print("=" * 60)
    print(f"Classes with reference images: {len(signs_metadata)}")
    print(f"  from official test folder: {source_summary['from_test_folder']}")
    print(f"  from train folder fallback: {source_summary['from_train_fallback']}")
    print(f"  missing (no image found):   {source_summary['missing']}")
    print(f"\nImages written under: {PUBLIC_SIGNS_DIR}")
    print(f"Metadata written to:   {metadata_path}")
    print("\nAll images are real photos copied from your actual dataset - "
          "none are generated, synthetic, or from the internet.")


if __name__ == "__main__":
    main()
