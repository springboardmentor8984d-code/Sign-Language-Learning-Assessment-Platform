"""
benchmark_pipeline.py
------------------------
Sprint 1 / Phase 4: lightweight, reproducible timing of the real-time
recognition pipeline's components, WITHOUT requiring a physical webcam
or a real hand/face photo (none was available in this environment).

What this measures honestly:
  - Per-call cost of each MediaPipe model (face, pose, hands) on
    frames of the actual resolutions the app uses, run many times for
    stable statistics. These calls run their full internal graph
    whether or not something is detected, so this is a fair read on
    their raw per-frame CPU cost.
  - Real model inference latency (predict_proba) using the ACTUAL
    trained model (models/checkpoints/model_v*.joblib) and REAL
    feature rows sampled from reports/normalized_landmarks.csv (not
    synthetic data).
  - Full FrameValidators.validate() cost on a "no person in frame"
    input (a legitimate, common real-world path: cheapest case,
    exits after face detection only).

What this CANNOT measure in this sandboxed environment (no camera, no
network access to fetch a sample photo):
  - End-to-end webcam capture -> browser JPEG encode -> HTTP upload ->
    network round-trip -> full "ok" path (face + pose + hand all
    succeeding) -> response render latency, with a REAL human in
    frame.
  - Actual achieved FPS during a live practice session.

Run this yourself on your machine with a webcam for those numbers -
see docs/performance_baseline.md for exact instructions.
"""

import statistics
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.ai.ml.inference.frame_validators import FrameValidators  # noqa: E402
from app.ai.ml.inference.model_loader import load_latest_model  # noqa: E402

REPORTS_DIR = Path(__file__).resolve().parents[1] / "reports"
N_ITER = 40


def timed(fn, n=N_ITER):
    times_ms = []
    for _ in range(n):
        start = time.perf_counter()
        fn()
        times_ms.append((time.perf_counter() - start) * 1000)
    return {
        "n": n,
        "mean_ms": round(statistics.mean(times_ms), 2),
        "median_ms": round(statistics.median(times_ms), 2),
        "p95_ms": round(sorted(times_ms)[int(n * 0.95) - 1], 2),
        "min_ms": round(min(times_ms), 2),
        "max_ms": round(max(times_ms), 2),
    }


def main():
    results = {}

    frame_640 = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
    frame_720p = np.random.randint(0, 255, (720, 1280, 3), dtype=np.uint8)

    validators = FrameValidators()
    rgb_640 = cv2.cvtColor(frame_640, cv2.COLOR_BGR2RGB)
    rgb_720 = cv2.cvtColor(frame_720p, cv2.COLOR_BGR2RGB)

    print("Benchmarking face detector (640x480)...")
    results["face_detector_640x480"] = timed(lambda: validators.face_detector.process(rgb_640))

    print("Benchmarking face detector (1280x720)...")
    results["face_detector_1280x720"] = timed(lambda: validators.face_detector.process(rgb_720))

    if validators.pose_detector is not None:
        print("Benchmarking pose detector, model_complexity=0 (640x480)...")
        results["pose_detector_640x480"] = timed(lambda: validators.pose_detector.process(rgb_640))
    else:
        results["pose_detector_640x480"] = "unavailable (pose model failed to load in this environment)"

    print("Benchmarking hands detector (640x480)...")
    results["hands_detector_640x480"] = timed(lambda: validators.hands_detector.process(rgb_640))

    print("Benchmarking FrameValidators.validate() end-to-end on a no-person frame (640x480)...")
    results["validate_no_person_640x480"] = timed(lambda: validators.validate(frame_640))

    validators.close()

    print("Benchmarking real model inference (predict_proba) on real feature rows...")
    model, version = load_latest_model()
    if model is not None:
        df = pd.read_csv(REPORTS_DIR / "normalized_landmarks.csv")
        feature_cols = [c for c in df.columns if c != "label"]
        sample_rows = df[feature_cols].sample(n=min(N_ITER, len(df)), random_state=42).values.tolist()
        idx = {"i": 0}

        def run_predict():
            row = sample_rows[idx["i"] % len(sample_rows)]
            idx["i"] += 1
            model.predict_proba([row])

        results["model_predict_proba"] = timed(run_predict, n=len(sample_rows))
        results["model_version"] = version
    else:
        results["model_predict_proba"] = "no trained model found in models/checkpoints/"

    print("\n" + "=" * 60)
    print("RESULTS")
    print("=" * 60)
    for key, value in results.items():
        print(f"{key}: {value}")

    return results


if __name__ == "__main__":
    main()
