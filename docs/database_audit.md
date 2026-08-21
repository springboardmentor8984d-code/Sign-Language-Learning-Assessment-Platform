# Database Audit (Sprint 3, Phase 1)

Every place the app currently stores or reads state, found by re-reading
the actual code (not assumed), classified into one of:

- **STATIC CONTENT** - source-of-truth data authored in code, becomes seed data
- **DATABASE ENTITY** - genuinely transactional application state -> PostgreSQL
- **GENERATED ARTIFACT** - derived output, safe to regenerate, not a source of truth
- **ML ARTIFACT** - training data / model binaries - explicitly out of scope for PostgreSQL
- **TEMPORARY RUNTIME STATE** - in-memory only, must never be persisted

| Location | What it holds | Classification | Sprint 3 disposition |
|---|---|---|---|
| `reports/users.json` | User accounts, password hashes, roles | **DATABASE ENTITY** | Migrated to `users` table via `UserRepository`. Legacy file migrated once by `scripts/migrate_legacy_data.py`, then the JSON file is left in place untouched (not deleted) as a pre-migration backup. |
| `reports/sessions.json` | Practice session start/end/lesson | **DATABASE ENTITY** | Migrated to `practice_sessions` table. |
| `reports/attempts_log.json` | Every submitted assessment attempt | **DATABASE ENTITY** | Migrated to `assessment_records` table. This is the biggest table and the one most worth real relational modeling (indexed by user/lesson/created_at for the dashboard and future history endpoints). |
| `reports/lesson_views.json` | Which lessons have been opened (Sprint 2's completion signal for dynamic signs) | **DATABASE ENTITY** | Migrated to `learner_lesson_progress.viewed_at`. |
| `app/content/alphabet_content.py` | Raw A-Z letter descriptions/instructions/hand-shapes | **STATIC CONTENT** | Stays as the authored source file - not deleted, not duplicated. `scripts/seed_courses.py` reads it and idempotently upserts `courses`/`course_modules`/`lessons` rows from it. |
| `app/content/course_service.py`'s in-memory build | Course/Module/Lesson objects built fresh on every process start | **DATABASE ENTITY** (was TEMPORARY RUNTIME STATE) | Replaced by `CourseRepository` reads from the `courses`/`course_modules`/`lessons` tables. The in-memory build is gone; the seed script is now the only thing that constructs this content from `alphabet_content.py`. |
| `app/content/recognition_support.py` | Live model `classes_` capability check | **Neither - a computation, not storage** | Unchanged. Still queries the real deployed model at seed/refresh time. `lessons.recognition_available` is a stored *snapshot* of this computation (see `docs/database_architecture.md` for why, and how to refresh it). |
| `models/checkpoints/model_v1.joblib` | Trained RandomForest model | **ML ARTIFACT** | Never touched. Not going into PostgreSQL, per explicit instruction. |
| `reports/landmarks.csv`, `normalized_landmarks.csv`, `train.csv`, `validation.csv`, `test.csv` | Training/eval landmark datasets | **ML ARTIFACT** | Never touched. |
| `reports/dataset_report.json`, `training_report.json`, `model_v1_evaluation.json` | Training/eval run summaries | **ML ARTIFACT / GENERATED ARTIFACT** | Never touched - these describe the model, not the application's transactional state. |
| `reports/assessment_report.json/.pdf/.xlsx` | Rendered report exports | **GENERATED ARTIFACT** | Still generated as files on disk (Phase 25) - now sourced from `AssessmentRepository`/`ProgressRepository` queries instead of re-reading `attempts_log.json`. The binary PDF/Excel files themselves are never stored in PostgreSQL. |
| `app/ai/ml/inference/realtime_pipeline.py`'s per-session `RealtimeGestureSession` objects (`landmark_buffer`, `prediction_window`, latency stats) | Live, per-frame temporal stability state | **TEMPORARY RUNTIME STATE** | Stays exactly as-is, in memory, keyed by `session_id` in a process-local dict. This is the crux of Phase 13 - this state changes many times per second and must never touch the database. Only the *outcome* of a session (a submitted, accepted attempt) becomes a database write. |
| `reports/model_v1_evaluation.json`, `experiments/experiment_001/*` | Model evaluation / synthetic experiment records | **ML ARTIFACT** | Untouched. |

## What this means concretely

**Goes into PostgreSQL:** users, learner profiles (new this sprint),
courses, course modules, lessons, practice sessions, assessment
records, learner lesson progress (viewed/practiced tracking).

**Never goes into PostgreSQL:** webcam frames, per-frame landmark
vectors, the trained model file, training/validation/test CSVs, the
live temporal stability buffer, generated PDF/Excel binaries.

**Becomes seed data, not hand-entered rows:** the full A-Z course
content - `alphabet_content.py` remains the single authored source;
the database is a materialization of it, kept in sync by re-running
the idempotent seed script, not by hand-editing rows.
