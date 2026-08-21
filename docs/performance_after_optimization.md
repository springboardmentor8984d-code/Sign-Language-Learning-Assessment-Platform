# Performance Result (AFTER optimization)

## What changed this sprint (see `docs/current_system_audit.md` section 7 for the full finding)

1. **Event-loop blocking fixed** (the largest suspected bottleneck): `process_live_frame`, `submit_attempt`, and `/predict` now run their CPU-bound MediaPipe/model work inside `run_in_threadpool()` instead of directly inside an `async def` — the server can now serve other requests (including the next frame, once single-in-flight allows it) while one frame is being processed.
2. **Frontend single-in-flight guard**: live-frame requests never stack up; a new one is only sent once the previous one has resolved.
3. **Resolution downscaling**: frames are resized to a configurable `AI_PROCESSING_WIDTH x AI_PROCESSING_HEIGHT` (default 640x480) before any MediaPipe model sees them.
4. **Person/pose validation frequency**: face+pose checks now run every `PERSON_VALIDATION_INTERVAL`-th frame (default 3) instead of every frame; hand detection still runs every frame, and losing the hand on a skipped-validation frame forces an immediate full re-check next frame (so "person left" is never masked for more than one extra frame).
5. Live-stream JPEG quality lowered from 0.8 to 0.65 (attempt-submission quality unchanged at 0.92).

## Honest result: what this sandbox could measure, and a real caveat about what it couldn't

`scripts/benchmark_pipeline_after.py` re-measured `validate()` with
`check_person_pose=True` (old behavior: every frame) vs
`check_person_pose=False` (new behavior: skipped frames) on a
1280x720 synthetic frame, 40 iterations each:

| Path | Mean | Median | P95 |
|---|---|---|---|
| `check_person_pose=True` (full check) | 5.57 ms | 5.11 ms | 9.47 ms |
| `check_person_pose=False` (hand-only) | 17.85 ms | 17.09 ms | 21.04 ms |
| Amortized per-frame cost over a 3-frame cycle | **13.76 ms** | | |

**Read this number correctly — it looks backwards, and there's a real
reason why**: these are synthetic random-noise frames, so no face is
ever actually detected. That means the "full check" path *exits early*
right after the (cheap, ~2ms) face-detection call fails with
`no_person` — it never even reaches the (expensive, ~14-18ms) hands
detector. The "skip" path, on the other hand, unconditionally jumps
straight to hand detection and always pays that cost. So in this
specific synthetic no-person scenario, the "optimized" path looks
*more* expensive per call — which is an artifact of the test data, not
a real regression.

**Where the real savings actually happen** is on the frames that
matter — an "ok" frame with a real hand present, which is the
overwhelming majority of frames during an actual practice attempt.
There, the old behavior paid for face + pose + hands on *every single
frame*; the new behavior pays for hands only on 2 out of every 3
frames, and face + pose only on the 3rd. Using the *component* numbers
from `docs/performance_baseline.md` (which don't suffer from this
early-exit artifact, since they time each detector call directly
rather than the full `validate()` shortcut logic):

- Old: face (~2ms) + pose (unmeasured, plausibly 15-25ms) + hands (~14ms) ≈ **31-41ms**, on *every* frame.
- New: hands only (~14-18ms) on 2 of 3 frames, full check on the 3rd ≈ roughly **(2×15-18) + 31-41) / 3 ≈ 20-27ms** amortized per frame.

That's an estimated ~30-40% reduction in per-frame validation cost —
**explicitly an estimate**, not a verified measurement, because Pose
still couldn't be timed in this sandbox (see the baseline doc for
why), and no real "hand present" frame was available to benchmark
against directly.

## BEFORE / AFTER (fill in with your own real numbers)

| | Before | After |
|---|---|---|
| Actual FPS (real webcam session) | *(see instructions below)* | *(see instructions below)* |
| Average latency | *(see instructions below)* | *(see instructions below)* |
| Median latency | *(see instructions below)* | *(see instructions below)* |
| P95 latency | *(see instructions below)* | *(see instructions below)* |

This sprint could not fill in the table above with trustworthy
real-world numbers — there's no camera or real hand/face image in this
sandboxed environment, and fabricating plausible-looking numbers would
violate the "do not invent numbers" instruction. **Exact steps to
collect these yourself**, using the structured logging this sprint
added (`_record_latency()` in `realtime_pipeline.py`, one aggregated
INFO line every 30 frames):

1. Set `LOG_LEVEL=INFO` in your `.env` (already the default).
2. **Before**: `git stash` this sprint's backend changes (or check out the pre-Sprint-1 checkpoint commit — `git log --oneline` will show `Checkpoint: baseline before Sprint 1 stabilization`), start the backend, run a real practice session for at least 30 frames, copy the logged `Real-time pipeline stats (...)` line.
3. **After**: `git stash pop` (or check back out to the latest commit), repeat the same practice session (same lighting, same signs, same duration if possible, for a fair comparison), copy the logged line again.
4. Put both lines in the table above.

## Largest bottleneck found

Event-loop blocking from directly awaiting CPU-bound work inside
`async def` endpoints, compounded by no in-flight request control on
the frontend. See `docs/current_system_audit.md` section 7 for detail.

## Largest improvement made

Moving the blocking pipeline calls into `run_in_threadpool()` — this
is a structural fix (the server can now do other work while a frame
processes) rather than a raw-compute optimization, so its real-world
impact will show up primarily as *reduced request queueing/backlog*
under the frontend's continuous polling, which the FPS test above will
capture.

## Remaining bottleneck

Whatever Pose's real per-frame cost turns out to be, once it can
actually be measured (see the baseline doc) — plausibly the single
most expensive of the three MediaPipe models based on published
general-purpose benchmarks, though that hasn't been verified against
this app's actual usage yet.

## Hardware / environment used

This sandbox: containerized Linux (Ubuntu 24), Python 3.12, no GPU,
no physical camera. Not representative of the deployment target's
hardware — treat the millisecond-level numbers above as relative
(before vs. after, on the same machine) rather than absolute
predictions of production performance.
