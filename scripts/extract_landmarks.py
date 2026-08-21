"""
extract_landmarks.py
----------------------
Task 1: Landmark Extraction Pipeline.

This module only does extraction - it deliberately does NOT save
anything. dataset_builder.py (Task 2) and validator.py (Task 3) both
import iter_dataset_samples() from here so the expensive MediaPipe
pass only needs to run once when orchestrated together (see
preprocessing_service.py).

Running this file directly demonstrates that extraction works
correctly on a few sample images (prints results, saves nothing),
exactly as the task asks.
"""

import argparse
from pathlib import Path

import cv2
import mediapipe as mp

from dataset_utils import find_datasets_dir, list_class_dirs, clean_label, IMAGE_EXTENSIONS

NUM_LANDMARKS = 21


def create_hand_detector():
    """static_image_mode=True is correct for independent images (not a video stream)."""
    return mp.solutions.hands.Hands(
        static_image_mode=True,
        max_num_hands=1,
        min_detection_confidence=0.5,
    )


def extract_single_image(image_path: Path, hands_detector) -> dict:
    """
    Returns a dict describing what happened for this one image:
      {"status": "success", "landmarks": [63 floats]}
      {"status": "no_hand", "landmarks": None}
      {"status": "unreadable", "landmarks": None}
    """
    image = cv2.imread(str(image_path))
    if image is None:
        return {"status": "unreadable", "landmarks": None}

    rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    results = hands_detector.process(rgb_image)

    if not results.multi_hand_landmarks:
        return {"status": "no_hand", "landmarks": None}

    hand_landmarks = results.multi_hand_landmarks[0]
    flat_values = []
    for lm in hand_landmarks.landmark:
        flat_values.extend([round(lm.x, 5), round(lm.y, 5), round(lm.z, 5)])

    return {"status": "success", "landmarks": flat_values}


def iter_dataset_samples(datasets_dir: Path, hands_detector=None, limit: int | None = None):
    """
    Traverses every ASL class folder and yields one record per image:
        {"image_path": Path, "label": str, "status": ..., "landmarks": ...}

    If hands_detector is None, a new one is created and closed
    internally (convenient for standalone use); pass one in when the
    caller wants to reuse a single detector across many calls.
    """
    _, class_dirs = list_class_dirs(datasets_dir)

    owns_detector = hands_detector is None
    if owns_detector:
        hands_detector = create_hand_detector()

    try:
        for class_dir in class_dirs:
            label = clean_label(class_dir.name)
            image_files = sorted(
                f for f in class_dir.iterdir()
                if f.is_file() and f.suffix.lower() in IMAGE_EXTENSIONS
            )
            if limit is not None:
                image_files = image_files[:limit]

            for image_path in image_files:
                result = extract_single_image(image_path, hands_detector)
                yield {"image_path": image_path, "label": label, **result}
    finally:
        if owns_detector:
            hands_detector.close()


def main():
    """
    Task 1 demo: run extraction on a handful of images per class and
    PRINT the results only - nothing is saved. This is just to verify
    extraction works correctly before dataset_builder.py wires it up
    to actually produce landmarks.csv.
    """
    parser = argparse.ArgumentParser(description="Verify hand landmark extraction works (no saving).")
    parser.add_argument("--datasets-dir", type=str, default=None)
    parser.add_argument("--limit", type=int, default=3, help="Images per class to test with (default: 3)")
    args = parser.parse_args()

    datasets_dir = Path(args.datasets_dir) if args.datasets_dir else find_datasets_dir(Path(__file__).parent)
    print(f"Using datasets directory: {datasets_dir}")
    print(f"Testing extraction on up to {args.limit} image(s) per class...\n")

    counts = {"success": 0, "no_hand": 0, "unreadable": 0}
    for record in iter_dataset_samples(datasets_dir, limit=args.limit):
        counts[record["status"]] += 1
        status_symbol = {"success": "OK", "no_hand": "no hand", "unreadable": "unreadable"}[record["status"]]
        preview = ""
        if record["status"] == "success":
            preview = f"  (first 3 values: {record['landmarks'][:3]}, total {len(record['landmarks'])} values)"
        print(f"  [{status_symbol:>10}] {record['label']:<4} {record['image_path'].name}{preview}")

    print("\nExtraction verification summary (nothing was saved):")
    print(f"  success    : {counts['success']}")
    print(f"  no_hand    : {counts['no_hand']}")
    print(f"  unreadable : {counts['unreadable']}")


if __name__ == "__main__":
    main()
