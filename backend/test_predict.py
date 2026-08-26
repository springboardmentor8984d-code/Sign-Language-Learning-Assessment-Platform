"""
test_predict.py

Standalone sanity check for the running FastAPI server - sends REAL
reference images (from public/signs/asl/, generated in Phase 3) to
/api/predict/asl and checks the prediction matches the expected letter.

Run the server first in a separate terminal:
    cd backend
    uvicorn app.main:app --reload --port 8000

Then in another terminal:
    pip install requests
    python backend\\test_predict.py
"""

import json
from pathlib import Path

import requests

PROJECT_ROOT = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform2")
SIGNS_METADATA = PROJECT_ROOT / "metadata" / "signs.json"
API_URL = "http://127.0.0.1:8000/api/predict/asl"
HEALTH_URL = "http://127.0.0.1:8000/api/health"


def main():
    print("Checking server health...")
    try:
        r = requests.get(HEALTH_URL, timeout=5)
        r.raise_for_status()
        print(json.dumps(r.json(), indent=2))
    except requests.exceptions.ConnectionError:
        print(f"!! Could not connect to {HEALTH_URL}")
        print("!! Is the server running? (uvicorn app.main:app --reload --port 8000)")
        return

    with open(SIGNS_METADATA, "r", encoding="utf-8") as f:
        signs = json.load(f)

    print(f"\nTesting {len(signs)} real reference images against the live API...\n")

    correct = 0
    total = 0
    for label, info in sorted(signs.items()):
        img_path = PROJECT_ROOT / "public" / info["reference_image"].lstrip("/")
        if not img_path.exists():
            print(f"  !! Missing file for {label}: {img_path}")
            continue

        with open(img_path, "rb") as f:
            files = {"file": (img_path.name, f, "image/jpeg")}
            resp = requests.post(API_URL, files=files, timeout=10)

        if resp.status_code != 200:
            print(f"  {label:8s} !! HTTP {resp.status_code}: {resp.text}")
            continue

        result = resp.json()
        predicted = result["prediction"]
        confidence = result["confidence"]
        is_correct = (predicted == label)
        correct += int(is_correct)
        total += 1

        mark = "OK " if is_correct else "XX "
        print(f"  {mark} {label:8s} predicted={predicted:8s} confidence={confidence:.4f}")

    print(f"\n{correct}/{total} correct via the live API.")
    print("(This calls the actual FastAPI endpoint over HTTP, not the model directly - "
          "confirms the whole request/response path works with real inference.)")


if __name__ == "__main__":
    main()
