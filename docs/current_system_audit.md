# Current System Audit

Sprint 1, Phase 1. This was written by actually reading the code and
running it (backend imported, a real Uvicorn server started, endpoints
curled, a frontend build run, a benchmark script run against the real
model on real held-out data) — not by assuming a feature works because
a file with the right name exists.

Legend used throughout this doc:

| Tag | Meaning |
|---|---|
| REAL | Does what it claims, verified by reading the logic (and, where noted, by running it) |
| STUB | Present but incomplete / partially wired |
| HARDCODED | Works, but a fixed value stands in for something that should be configurable/dynamic |
| SYNTHETIC | Real code, but exercised only with fabricated data - not a real-world result |
| UNUSED | Exists in the repo but nothing calls it in the live app |

---

## 1. Existing architecture

```
React Frontend (Vite)
        |
   REST API (fetch, JSON + multipart)
        |
FastAPI Backend (app/main.py)
        |
   API routers (app/api/*.py)
        |
   Services (app/services/*.py)  <-- business logic, JSON-file persistence
        |
   AI Engine (app/ai/*)
        |
   MediaPipe (face, pose, hands)
        |
   Landmark extraction -> normalization -> 63-d feature vector
        |
   RandomForestClassifier (models/checkpoints/model_v1.joblib)
        |
   Assessment / Feedback / Progress / Reports
```

This matches the spec's original architecture diagram at the module
level. **REAL** — verified by tracing imports from `main.py` down to
`predict_proba()`.

## 2. Existing working features (by module)

| Module | Status | Notes |
|---|---|---|
| Auth (register/login/JWT) | **REAL** | PBKDF2-HMAC-SHA256 password hashing (260k iterations, random salt per user), real JWT issuance/verification with `pyjwt`. Storage is a flat `reports/users.json`. |
| Role-based access control | **STUB** | Roles (`learner`/`instructor`/`accessibility_trainer`/`administrator`) exist on the user model and are embedded in the JWT, but no route currently checks role — `get_current_user` only verifies the token is valid, not what it's allowed to do. Any authenticated user can call any authenticated route. Flagged as out of scope for this sprint per your instructions ("full RBAC comes in a later sprint") — not touched. |
| OAuth2 login | **UNUSED / not built** | Not present anywhere in the codebase despite being listed in the original SRS. |
| Lesson content (A-E lessons) | **REAL, but HARDCODED** | `lesson_service.py` returns a Python list literal, 5 lessons (A-E). No DB, no admin CRUD. Matches "lessons currently available for some alphabet signs" from your brief. |
| Gesture recognition (single image) | **REAL** | `predictor.py`: MediaPipe Hands (static_image_mode) -> 63 raw features -> `normalize_row()` -> `RandomForestClassifier.predict_proba()`. Genuinely functional, not a stub. |
| Real-time recognition pipeline | **REAL** | `realtime_pipeline.py` + `frame_validators.py`: person count -> pose visibility -> hand presence/framing -> landmarks -> normalize -> predict -> temporal stability window. All of this executes real logic per frame, not mocked. |
| Person / multi-person / pose / partial-hand validation | **REAL** | `frame_validators.py` uses 3 separate MediaPipe models (face detection for person-count, pose for body visibility, hands for the actual sign) with distinct, real logic for each failure mode (`no_person`, `multiple_people`, `partial_body`, `no_hand`, `partial_hand`). |
| Temporal buffer | **REAL, currently unconsumed** | `RealtimeGestureSession.landmark_buffer` is a bounded `deque(maxlen=25)` that genuinely fills with real normalized landmarks every frame. Nothing reads from it yet — it's explicitly built as the future input for a sequence model (LSTM/Transformer), which is out of scope for this sprint and for the current classifier (a per-frame classifier has no use for a landmark history). Not a bug — documented in the code's own docstring as forward-looking infrastructure. |
| Stable gesture detection | **REAL** | `_check_stability()`: N consecutive matching predictions (default 5) above a confidence threshold before a gesture is "accepted." Verified with unit tests this sprint (`test_realtime_pipeline.py`). |
| Practice sessions | **REAL** | `session_service.py`: session start/end, attempt counting, JSON persistence to `reports/sessions.json`. |
| Assessment / attempt submission | **REAL** | `assessment_service.py`: runs a full prediction on the submitted frame, compares to the lesson's expected sign, logs to `reports/attempts_log.json`. |
| Progress dashboard / analytics | **REAL** | `progress_service.py`: real aggregation over `attempts_log.json` — accuracy %, weakest/strongest signs, streak (consecutive practice days), confidence trend. Covered by new unit tests this sprint. |
| Reports (JSON/PDF/Excel export) | **REAL** | Uses `fpdf2` and `openpyxl` to genuinely render `reports/assessment_report.pdf` / `.xlsx` — confirmed these files exist and are non-trivial in size, not empty placeholders. |
| Instructor / Admin / Accessibility Trainer dashboards | **UNUSED / not built** | Only the Learner dashboard exists on the frontend. Explicitly out of scope for this sprint per your instructions. |
| Certification, notifications, recommendation engine, XGBoost analytics | **UNUSED / not built** | Not present. Explicitly out of scope for this sprint. |

## 3. Existing APIs (as actually registered in `main.py`)

`/health`, `/ready` (new this sprint), `/auth/register`, `/auth/login`,
`/auth/me`, `/predict`, `/lessons`, `/lessons/{id}`, `/practice/start`,
`/practice/{id}/live-frame`, `/practice/{id}/attempt`,
`/practice/{id}/end`, `/practice/{id}/review`, `/preprocess`,
`/progress/dashboard`, `/progress/sign/{sign}`,
`/progress/assessment-report`, `/reports/...` (PDF/Excel export).
**REAL** — confirmed by loading the app and listing registered routes.

## 4. AI pipeline (frame-by-frame, live path)

```
Webcam frame (browser canvas, JPEG)
  -> POST /practice/{id}/live-frame (multipart)
  -> cv2.imdecode
  -> downscale to AI_PROCESSING_WIDTH x HEIGHT (NEW this sprint)
  -> FrameValidators.validate()
       -> face detector (person count)      [now skippable per-frame, see Phase 5]
       -> pose detector (body visibility)   [now skippable per-frame, see Phase 5]
       -> hands detector (hand presence/framing)   [always runs]
  -> normalize_row() -> 63-d feature vector
  -> RandomForestClassifier.predict_proba()
  -> confidence threshold -> stability window -> RealtimeFrameResult
  -> JSON response -> frontend
```

**REAL**, all the way through — this is not a mocked pipeline.

## 5. Persistence currently used

Everything is flat JSON files under `reports/`: `users.json`,
`sessions.json`, `attempts_log.json`. **HARDCODED / not the spec's
PostgreSQL+MongoDB** — appropriate for a student capstone at this
stage, explicitly out of scope to migrate this sprint per your
instructions. Flagging so it's not mistaken for the final design.

## 6. Security risks found (addressed this sprint, see Phase 3 below for what changed)

1. **JWT secret key fallback with no production guard.** `SECRET_KEY` came from an env var with a hardcoded dev fallback (`"dev-secret-change-me"`) and nothing stopped that fallback from silently being used in production — meaning anyone could forge a valid login token by signing with the well-known default string if a real deployment forgot to set the env var. **Fixed**: `get_secret_key()` now raises at call time if `APP_ENV=production` and the key is still the dev default.
2. **No CORS policy at all.** Not a live risk under the current same-origin deployment (FastAPI serves the built frontend), but there was no `CORSMiddleware`, so if the frontend were ever hosted separately, requests would simply fail rather than being deliberately restricted. **Fixed**: optional, config-driven CORS middleware (`CORS_ORIGINS`), off by default.
3. **Unhandled exceptions could leak stack traces.** No global exception handler existed; an unexpected error inside a route would surface FastAPI's default traceback-shaped response in debug mode. **Fixed**: a global handler now logs the full traceback server-side and returns a generic `INTERNAL_ERROR` envelope to the client.
4. **Passwords**: already handled correctly before this sprint — PBKDF2-HMAC-SHA256, per-user random salt, 260,000 iterations, never logged or returned to callers. No change needed.
5. **Static file serving**: `StaticFiles` is used for both the built frontend and `reports/`, which is the standard safe FastAPI pattern (no raw filesystem path built from user input anywhere in the routes) — no path-traversal issue found.

## 7. Performance risks found

See `docs/performance_baseline.md` and `docs/performance_after_optimization.md`
for the full detail and real measurements. Summary:

1. **All 3 MediaPipe models ran on every single frame** (face + pose + hands), even though the person/pose result rarely changes frame-to-frame during a practice attempt. **Addressed**: person/pose validation frequency is now configurable (`PERSON_VALIDATION_INTERVAL`, default every 3rd frame), hand detection still runs every frame so responsiveness to hand loss is unaffected.
2. **Full camera resolution was processed by MediaPipe with no downscaling.** **Addressed**: frames are now downscaled to a configurable `AI_PROCESSING_WIDTH x AI_PROCESSING_HEIGHT` (default 640x480) before detection; the visible `<video>` preview in the browser is untouched.
3. **The single biggest finding**: `process_live_frame` and `submit_attempt` in `practice.py`, and `/predict` in `predictions.py`, were declared `async def` but called CPU-bound MediaPipe/scikit-learn code **directly**, which blocks the entire asyncio event loop for the duration of that call (several to tens of milliseconds per frame). With no concurrency control on top, this meant the whole server — including `/health`, other users' requests, anything — queued up behind every single video frame being processed. **Addressed**: these calls now run inside `run_in_threadpool()`, off the event loop.
4. **No single-in-flight guard on the frontend's live-frame polling loop.** `setInterval(runLiveFrame, 500)` fired on a fixed clock regardless of whether the previous request had returned, so if backend latency ever exceeded 500ms, requests could start stacking up. **Addressed**: a ref-based in-flight guard now skips a tick entirely if the previous one hasn't resolved yet.
5. Live-frame JPEG quality was 0.8 for a stream sent multiple times per second. **Addressed**: lowered to 0.65 (within the 0.60-0.70 range asked for) for the live stream only — the one-shot attempt-submission JPEG (quality 0.92) is untouched, since that only fires once per attempt and quality matters more there.
6. The MediaPipe model and the RandomForest model were already loaded once and reused (module-level singletons / `@lru_cache`-style loader) — **no change needed**, this was already correct.

## 8. Technical debt

- No role-based access control enforcement (see #2 in section 2).
- Persistence is flat JSON files, not a real database — fine for a capstone at this stage, will need real transactional storage once concurrent multi-user usage matters.
- The deployed classifier is a per-frame `RandomForestClassifier` on static hand landmarks — it structurally cannot represent motion-based signs (this is exactly why the model's 24 classes exclude "J" and "Z," the two ASL letters that require motion. This is a legitimate architectural limitation, not a bug — a sequence model (LSTM/GRU/Transformer) would be needed for dynamic/word-level signs, and the `landmark_buffer` groundwork for that already exists unused, per section 2).
- `lesson_service.py` is a hardcoded 5-lesson list; no content-management path exists yet for the rest of the alphabet or word-level lessons.
- Pose landmark model asset (`pose_landmark_lite.tflite`) is downloaded from Google's servers on first use rather than bundled — in a network-restricted environment (this sandbox included — see Phase 4 notes) this download silently fails and body-visibility (`partial_body`) checks are disabled, while everything else keeps working. This is handled gracefully in code (try/except around Pose init) but is worth knowing about before a from-scratch deployment on an offline or firewalled host: bundle the `.tflite` file or pre-warm it during the Docker image build.

## 9. Hardcoded / dummy functionality

- `experiments/experiment_001/` is a clearly self-labeled synthetic smoke test (its own `notes.md` says so) used only to prove the experiment-tracking pipeline works end-to-end — its 100% accuracy is **not** a real result and was never presented as one anywhere in the app. Left in place, untouched, as instructed.
- The actually-deployed `model_v1.joblib` had never been evaluated against its own real held-out test set before this sprint — `training_report.json` only recorded dataset composition (sample counts per class), not the model's own accuracy/precision/recall. This sprint ran that evaluation for the first time and recorded it in `reports/model_v1_evaluation.json` and `docs/model_registry.md` (99.72% accuracy on 359 real held-out samples — a real number, not synthetic, but see the caveats in `model_registry.md` about what this dataset can and can't represent).

## 10. Missing tests (before this sprint)

There was no `tests/` directory and no test runner configured at all
before this sprint. `backend/tests/` now exists with 38 tests covering
normalization math, temporal buffer bounds, stability logic,
confidence-threshold status logic, auth (registration/login/JWT,
isolated from real user data), progress/report calculations, the
lessons API, health/readiness, and the new config guardrails. See
Phase 11 / the final report for the full list and how to run them.

## 11. High-risk modifications to avoid (going forward)

- Do not change `normalize_row()`'s math — it is shared, byte-for-byte, between training-time preprocessing and live inference; any change desynchronizes the deployed model from what it was trained on.
- Do not retrain or swap `model_v1.joblib` without re-running it through `reports/test.csv` first (see `docs/model_registry.md`) — there is now a real baseline to compare against.
- Do not change `PERSON_VALIDATION_INTERVAL`'s default without re-testing the "person leaves frame" responsiveness case (Test H/I in the regression checklist) — a too-large interval trades responsiveness for speed.
- Do not remove the `check_person_pose=False`-triggers-recheck-on-`no_hand` logic in `realtime_pipeline.py` — it's what keeps "person left frame" from being masked for more than one extra frame between validation cycles.

## 12. Recommended Sprint 1 changes (this is what was actually implemented — see the final report message for the complete list)

Centralized config, structured logging, standardized error envelope,
`/ready` endpoint, event-loop-blocking fix, resolution downscaling,
validation-frequency skipping, frontend single-in-flight guard,
baseline pytest suite, and this set of five docs.
