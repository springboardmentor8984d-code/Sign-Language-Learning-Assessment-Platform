"""
test_predict_wlasl.py

Sends REAL held-out WLASL test videos (processed/wlasl/test_manifest.csv)
to the live /api/predict/wlasl endpoint and checks predictions - focused
on the 14 deployable (SOLID) classes, since those are what the Practice
UI will actually expose.

Run the server first (in another terminal):
    cd backend
    uvicorn app.main:app --reload --port 8000

Then:
    py -3.13 backend\\test_predict_wlasl.py
"""

import csv
import json
from pathlib import Path

import requests

PROJECT_ROOT = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform2")
TEST_MANIFEST = PROJECT_ROOT / "processed" / "wlasl" / "test_manifest.csv"
DEPLOYABLE_PATH = PROJECT_ROOT / "processed" / "wlasl" / "deployable_classes.json"
API_URL = "http://127.0.0.1:8000/api/predict/wlasl"
HEALTH_URL = "http://127.0.0.1:8000/api/health"


def main():
    print("Checking server health...")
    try:
        r = requests.get(HEALTH_URL, timeout=10)
        r.raise_for_status()
        health = r.json()
        print(f"  WLASL classes: {health['wlasl_num_classes']}")
        print(f"  Deployable: {health['wlasl_deployable_classes']}")
    except requests.exceptions.ConnectionError:
        print(f"!! Could not connect to {HEALTH_URL} - is the server running?")
        return

    with open(DEPLOYABLE_PATH, "r", encoding="utf-8") as f:
        deployable = set(json.load(f)["deployable_classes"])

    with open(TEST_MANIFEST, "r", encoding="utf-8") as f:
        rows = [row for row in csv.DictReader(f) if row["gloss"] in deployable]

    print(f"\nTesting {len(rows)} real held-out videos (deployable classes only)...\n")

    correct, total = 0, 0
    for row in rows:
        video_path = Path(row["video_path"])
        if not video_path.exists():
            print(f"  !! Missing video file: {video_path}")
            continue

        with open(video_path, "rb") as f:
            files = {"file": (video_path.name, f, "video/mp4")}
            resp = requests.post(API_URL, files=files, timeout=60)

        if resp.status_code != 200:
            print(f"  {row['gloss']:15s} !! HTTP {resp.status_code}: {resp.text}")
            continue

        result = resp.json()
        predicted = result["prediction"]
        confidence = result["confidence"]
        is_correct = predicted == row["gloss"]
        correct += int(is_correct)
        total += 1

        mark = "OK " if is_correct else "XX "
        print(f"  {mark} expected={row['gloss']:15s} predicted={predicted:15s} "
              f"confidence={confidence:.4f}  frames_used={result['frames_used']}  "
              f"pose_detected={result['pose_detected']}")

    print(f"\n{correct}/{total} correct on deployable classes via the live API.")
    print("(This runs the full real-time pipeline: video upload -> live MediaPipe "
          "extraction -> normalization -> real LSTM inference, over actual HTTP.)")


if __name__ == "__main__":
    main()
