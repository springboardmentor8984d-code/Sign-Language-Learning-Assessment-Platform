# Database Migration Guide

Step-by-step setup for a fresh machine. Pick **either** Option A
(existing local PostgreSQL) or Option B (development-only Docker
container) - you don't need both.

## Option A: Install PostgreSQL locally

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install -y postgresql postgresql-contrib
sudo service postgresql start
```

**macOS (Homebrew):**
```bash
brew install postgresql@16
brew services start postgresql@16
```

**Windows:** install from https://www.postgresql.org/download/windows/
and use pgAdmin or `psql` from the Start Menu.

### Create the database and app user

```bash
sudo -u postgres psql -c "CREATE USER signpath WITH PASSWORD 'signpath_dev_pw' CREATEDB;"
sudo -u postgres psql -c "CREATE DATABASE signpath_dev OWNER signpath;"
sudo -u postgres psql -c "CREATE DATABASE signpath_test OWNER signpath;"  # for running the test suite
```

## Option B: Development-only Docker container

Requires Docker installed. This is NOT the production deployment setup
(see `docker-compose.dev.yml`'s own comments) - just a convenient way
to get a local PostgreSQL without installing it directly.

```bash
docker compose -f docker-compose.dev.yml up -d
```

This creates a `signpath_dev` database with the same user/password as
Option A. If you also want a `signpath_test` database, connect and
create it manually:
```bash
docker exec -it signpath-postgres-dev psql -U signpath -d signpath_dev -c "CREATE DATABASE signpath_test OWNER signpath;"
```

## Configure .env

```bash
cp .env.example .env
```

The default `DATABASE_URL` in `.env.example` already matches the setup
above - edit it only if you used different credentials/database names.

## Install Python dependencies

```bash
cd backend
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

## Run Alembic migrations

```bash
cd backend
python -m alembic upgrade head
```

This creates all tables (`users`, `learner_profiles`, `courses`,
`course_modules`, `lessons`, `practice_sessions`, `assessment_records`,
`learner_lesson_progress`) plus the `alembic_version` tracking table.

Verify:
```bash
psql -U signpath -d signpath_dev -c '\dt'
```

## Seed course content

```bash
cd backend
python scripts/seed_courses.py
```

Safe to re-run any time (idempotent - see
`docs/database_architecture.md`'s seeding section). Expected output:
```
Seeded 6 courses, 4 modules, 26 lessons.
```

## Migrate legacy JSON data (only if you have pre-Sprint-3 data)

If `reports/users.json`/`sessions.json`/`attempts_log.json` exist from
before this sprint:
```bash
cd backend
python scripts/migrate_legacy_data.py
```

Also idempotent - safe to re-run. The original JSON files are never
modified or deleted.

## Run the backend

```bash
cd backend
uvicorn app.main:app --reload
```

Check `GET /ready` - it should report:
```json
{"status": "ready", "model_loaded": true, "model_version": "v1", "database": "connected"}
```

## Run the frontend

```bash
cd frontend
npm install
npm run dev
```

## Run tests

Tests need a separate `signpath_test` database (created above) with
the same migrations applied:
```bash
cd backend
DATABASE_URL=postgresql+psycopg://signpath:signpath_dev_pw@localhost:5432/signpath_test python -m alembic upgrade head
DATABASE_URL=postgresql+psycopg://signpath:signpath_dev_pw@localhost:5432/signpath_test python scripts/seed_courses.py
pytest
```

(The test suite reads `SPRINT3_TEST_DATABASE_URL` if you need a
different test database URL than the default - see `tests/conftest.py`.)

Every test runs inside a transaction that's rolled back at teardown
(Phase 21) - the test suite never leaves data behind in
`signpath_test`, and never touches `signpath_dev` at all.

## Creating a new migration after changing a model

```bash
cd backend
python -m alembic revision --autogenerate -m "describe your change"
python -m alembic upgrade head
```

Always review the generated migration file before applying it -
autogenerate is a strong starting point, not a guarantee.
