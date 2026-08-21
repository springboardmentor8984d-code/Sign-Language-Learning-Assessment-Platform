# Production Foundation

Sprint 1 output: what the app's architecture, configuration, error
handling, logging, and performance strategy look like after
stabilization. This describes the *foundation*, not new SRS features —
those come in later sprints.

## Architecture (unchanged at the module level, hardened at the edges)

```
Frontend (React/Vite)
    |  fetch/multipart, VITE_API_BASE_URL-aware (api.js)
API (FastAPI routers)
    |  standardized error envelope, global exception handling
Validation (auth dependency, request schemas)
    |
AI Engine (predictor.py / realtime_pipeline.py)
    |  offloaded to threadpool - never blocks the event loop
MediaPipe (face / pose / hands)
    |  frames downscaled first; person/pose checks now frequency-limited
63 Features (normalize_row - shared training/inference implementation)
    |
Normalization
    |
Model (RandomForestClassifier, loaded once, cached)
    |
Temporal Stability (bounded deque, N-consecutive-frame agreement)
    |
Assessment / Feedback
    |
Frontend (single-in-flight polling, mount-safe state updates)
```

## Configuration management

Everything tunable lives in `backend/app/core/config.py`
(`pydantic-settings`, one shared `settings` object) and is overridable
via environment variables — see `.env.example` at the repo root for
the full list with safe defaults and comments. Nothing else in the app
reads `os.environ` directly anymore.

Key values: `APP_ENV`, `DEBUG`, `CORS_ORIGINS`, `SECRET_KEY`,
`TOKEN_EXPIRY_HOURS`, `MODEL_VERSION`, `CONFIDENCE_THRESHOLD`,
`TEMPORAL_BUFFER_SIZE`, `STABILITY_FRAME_COUNT`,
`PERSON_VALIDATION_INTERVAL`, `AI_PROCESSING_WIDTH/HEIGHT`,
`LOG_LEVEL`.

## Model lifecycle

See `docs/model_registry.md` for the full detail. Summary: one shared
loader (`model_loader.py`) picks the highest-numbered
`model_v*.joblib` automatically, or a pinned `MODEL_VERSION`; loads
once at process startup (via the FastAPI `lifespan` context manager)
and caches; version and load status are exposed on `GET /ready`.

## Error handling

Every error response — validation, "no hand detected," auth failure,
not-found, or an unexpected exception — comes back in the same shape:

```json
{"success": false, "error": {"code": "NO_HAND_DETECTED", "message": "No hand detected."}}
```

`HTTPException`-based responses additionally keep the pre-existing
`detail` field for backward compatibility with the frontend's existing
`api.js` error handling — nothing in the current frontend needed to
change to pick up the new envelope. Unhandled exceptions are logged
server-side with a full traceback and never surfaced to the client
beyond a generic `INTERNAL_ERROR` message.

## Logging

Standard library `logging`, configured once at startup
(`core/logging_config.py`). Per-frame inference detail is DEBUG-level
(silent by default); lifecycle events (startup, model load,
auth failures, unexpected exceptions) are INFO/WARNING/ERROR.
Real-time pipeline performance is reported as one aggregated INFO line
every 30 frames (mean/median/p95 latency, FPS) rather than per-frame
spam. Passwords, tokens, secrets, and full images are never logged.

## Performance optimizations

See `docs/performance_baseline.md` and
`docs/performance_after_optimization.md` for the full detail and
honest measurements/caveats. Summary: moved CPU-bound pipeline work
off the asyncio event loop (`run_in_threadpool`), added a frontend
single-in-flight guard, added configurable AI-processing-resolution
downscaling, and made person/pose validation frequency configurable
(full check every Nth frame, hand check every frame, with immediate
re-check triggered if the hand disappears mid-cycle).

## Frontend inference strategy

`Practice.jsx` polls `/practice/{id}/live-frame` on a fixed interval
(`LIVE_POLL_MS`, 500ms) but now guards against overlapping requests
with an in-flight ref — if the previous request hasn't resolved, the
next tick is skipped rather than firing another request on top of it.
Live-stream frames are JPEG-encoded at quality 0.65 (down from 0.8);
the one-shot attempt-submission frame stays at quality 0.92. Camera
tracks, the polling interval, and the in-flight guard are all torn
down on component unmount or when the selected lesson changes; a
`mountedRef` additionally prevents `setState` calls from a request
that resolves after the component has already unmounted.
