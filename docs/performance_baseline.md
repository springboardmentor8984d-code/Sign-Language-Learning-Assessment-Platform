# Performance Baseline (BEFORE optimization)

## What "2-2.5 FPS" means going in

You reported the live recognition throughput as approximately 2-2.5
FPS before this sprint. This document measures where that time was
actually going, using a reproducible benchmark script rather than
guessing. **The numbers below were measured, not invented** — but read
the honesty note first, it matters for interpreting them correctly.

## Honesty note: what this sandbox could and couldn't measure

This development environment has no physical webcam and no network
access to fetch a sample photo of a real face/hand (only package
registries are reachable). So `scripts/benchmark_pipeline.py`
measures:

- The real per-call cost of each MediaPipe model (face, pose, hands)
  on frames of the actual resolutions the app uses — these models run
  their full internal graph whether or not something is detected, so
  this is a fair read on raw per-frame CPU cost.
- Real inference latency (`predict_proba`) using the **actual deployed
  model** (`model_v1.joblib`) on **real feature rows** sampled from
  `reports/normalized_landmarks.csv` (not fabricated data).

It **cannot** measure, in this sandbox:

- True end-to-end webcam-frame -> JPEG-encode -> HTTP upload -> full
  "ok" path (face+pose+hand all succeeding) -> response, with a real
  person in frame.
- Actual achieved FPS during a live practice session.
- The Pose model's own cost at all — see below.

**Run `python scripts/benchmark_pipeline.py` yourself** on your
machine (with internet access, for the one-time Pose model asset
download) to fill in the one component this environment couldn't
measure. For true end-to-end FPS, run a real practice session with
`LOG_LEVEL=INFO` and watch the logs — see "How to get real FPS
numbers yourself" below.

## Measured component costs (before this sprint's changes)

40 iterations each, on synthetic frames of realistic size:

| Component | Mean | Median | P95 |
|---|---|---|---|
| Face detector, 640x480 | 2.24 ms | 1.97 ms | 2.31 ms |
| Face detector, 1280x720 | 2.18 ms | 2.13 ms | 2.38 ms |
| Hands detector, 640x480 | 14.41 ms | 12.76 ms | 14.30 ms |
| Pose detector | **not measured — see below** | | |
| Full `validate()` on a no-person frame (early exit after face check) | 2.09 ms | 2.05 ms | 2.28 ms |
| Model `predict_proba()` (real model, real feature rows) | 4.78 ms | 4.60 ms | 5.25 ms |

**Why Pose wasn't measured**: MediaPipe's Pose model
(`pose_landmark_lite.tflite`) is downloaded from Google's asset
servers on first use rather than bundled in the package. This
sandbox's network is restricted to package registries (pypi, npm,
etc.), so the download returned `HTTP Error 403: Forbidden`. This is
handled gracefully by the app itself (`frame_validators.py` catches
the failure and disables body-visibility checks rather than crashing —
confirmed working), but it means this environment genuinely cannot
report a Pose latency number. This is also a real deployment
consideration worth acting on separately: **pre-warm or bundle the
`.tflite` asset in the Docker image** so a production container
doesn't depend on reaching Google's servers at first request either.

## What this suggests about the real bottleneck

Adding up the components that *were* measured — face (~2ms) + hands
(~14ms) + model inference (~5ms) — comes to roughly 20ms per frame
even assuming Pose adds another 15-25ms (a plausible range for
`model_complexity=0`, based on the published MediaPipe benchmarks, but
explicitly **not** verified in this environment, so treat it as an
estimate, not a measurement). That's on the order of 35-45ms of actual
model-inference work — nowhere near the ~400-500ms/frame implied by
2-2.5 FPS.

That gap is the most important finding of this sprint's audit (see
`docs/current_system_audit.md`, section 7): **`process_live_frame` was
an `async def` FastAPI endpoint that called this CPU-bound pipeline
directly**, blocking the entire asyncio event loop for the full
duration of every single frame's processing. With the frontend firing
a new request every 500ms and no in-flight guard, and the backend
having no concurrency control, the realistic explanation for the
observed 2-2.5 FPS is event-loop contention and/or request pile-up —
not raw MediaPipe/model compute cost. Both of these were fixed this
sprint (see `docs/performance_after_optimization.md`).

## How to get real FPS numbers yourself

The app now logs a structured, aggregated performance summary every
30 processed frames (not per-frame — see `_record_latency()` in
`realtime_pipeline.py`) at INFO level:

```
Real-time pipeline stats (last 30 frames): mean=XX.XXms median=XX.XXms p95=XX.XXms fps=XX.X
```

To capture a real BEFORE/AFTER comparison on your machine:

1. `git log --oneline` — find the `Checkpoint: baseline before Sprint 1
   stabilization` commit made at the start of this sprint.
2. `git checkout <that commit hash> -- backend/` (or `git stash` your
   Sprint 1 changes) to temporarily run the pre-optimization code.
3. Start the backend with `LOG_LEVEL=INFO`, run a real practice
   session for at least 30 frames, note the logged stats line.
4. Restore the Sprint 1 changes (`git checkout HEAD -- backend/` or
   `git stash pop`), repeat the same practice session, compare the
   logged lines.

This gives you a trustworthy, real, environment-matched number instead
of anything inferred from this sandbox.
