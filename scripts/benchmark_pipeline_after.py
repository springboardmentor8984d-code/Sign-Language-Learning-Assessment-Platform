"""
benchmark_pipeline_after.py
------------------------------
Sprint 1 / Phase "performance result": re-measures the same components
as benchmark_pipeline.py, but exercising the two concrete optimizations
made in this sprint:

  1. Resolution downscaling (Phase 5.2) - frames are fed in at a
     larger-than-target resolution (1280x720, a common webcam default)
     to show the effect of downscale_for_ai() before detection.
  2. Person/pose validation frequency (Phase 5.1) - compares
     check_person_pose=True (every frame, the old behavior) against
     check_person_pose=False (skipped, the new in-between-frame
     behavior) and reports the blended/amortized cost across one
     PERSON_VALIDATION_INTERVAL cycle.

Same honesty note as benchmark_pipeline.py: no physical webcam or real
hand/face photo was available in this sandboxed environment, so this
measures component-level, reproducible costs on frames of realistic
size - not true end-to-end webcam FPS with a real person in frame.
See docs/performance_baseline.md for exact instructions to capture
that yourself.
"""

import statistics
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.ai.ml.inference.frame_validators import FrameValidators  # noqa: E402
from app.core.config import settings  # noqa: E402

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
    }


def main():
    frame_720p = np.random.randint(0, 255, (720, 1280, 3), dtype=np.uint8)
    validators = FrameValidators()

    print(f"AI_PROCESSING_WIDTH x HEIGHT = {settings.AI_PROCESSING_WIDTH}x{settings.AI_PROCESSING_HEIGHT}")
    print(f"PERSON_VALIDATION_INTERVAL = {settings.PERSON_VALIDATION_INTERVAL}")
    print()

    print("validate() on a 1280x720 frame, check_person_pose=True (full check, downscaled internally)...")
    full = timed(lambda: validators.validate(frame_720p, check_person_pose=True))
    print(full)

    print("validate() on a 1280x720 frame, check_person_pose=False (hand-only, downscaled internally)...")
    hand_only = timed(lambda: validators.validate(frame_720p, check_person_pose=False))
    print(hand_only)

    interval = max(1, settings.PERSON_VALIDATION_INTERVAL)
    amortized_mean = (full["mean_ms"] + (interval - 1) * hand_only["mean_ms"]) / interval
    print(f"\nAmortized mean cost per frame over one {interval}-frame validation cycle: "
          f"{round(amortized_mean, 2)} ms "
          f"(vs {full['mean_ms']} ms/frame if every frame ran the full check, as before this sprint)")

    validators.close()


if __name__ == "__main__":
    main()
