# Sprint 4 / Phase 0 — Existing Authentication System Audit

Performed before any Sprint 4 code changes. Classifies every existing
authentication-related piece of the Sprint 1–3 codebase as one of:
**REAL**, **PARTIAL**, **INSECURE**, **HARDCODED**, **STUB**, **UNUSED**.

## 1. Password hashing — `app/services/auth_service.py`

**Classification: REAL, but below Sprint 4's target algorithm.**

- Uses `hashlib.pbkdf2_hmac("sha256", ...)` with a random `uuid4` salt per
  user and 260,000 iterations, stored as `"{salt}${hex_digest}"`.
- This is a legitimate salted, iterated hash (comparable in spirit to
  Django's old PBKDF2 hasher). It is **not** plaintext, **not** a bare
  unsalted hash, and iteration count is reasonable.
- It is below Sprint 4's preferred algorithms (Argon2id/bcrypt), which
  are purpose-built password hashes with memory-hardness that PBKDF2
  lacks.
- **Decision (Phase 4):** move new hashes to Argon2id via `passlib`,
  while still verifying existing PBKDF2 hashes so no Sprint 1–3 user is
  locked out. See `docs/authentication_architecture.md` §Password
  Hashing Migration.

## 2. JWT generation/validation — `app/services/auth_service.py`

**Classification: REAL, but scope/lifetime were not production-shaped.**

- Uses `PyJWT`, `HS256`, a real `get_secret_key()` that intentionally
  fails startup in production if the dev secret wasn't overridden
  (`app/core/config.py`) — this part is already solid.
- Claims included `sub`, `email`, `role`, `iat`, `exp` — `email` is
  unnecessary in the token (Sprint 4 trims this) and there was no `jti`
  (needed for future denylisting / audit correlation).
- Token lifetime was `TOKEN_EXPIRY_HOURS = 24` — a single 24-hour
  access token with **no refresh token and no revocation mechanism**.
  Logging out only ever cleared the frontend's `localStorage`; the JWT
  itself remained valid for up to 24h after "logout." This is the main
  production gap Sprint 4 closes.

## 3. Registration / login — `app/api/auth.py`, `app/schemas/auth.py`

**Classification: REAL for the happy path; PARTIAL on production hardening.**

- `UserRegister` (Pydantic) has no `role` field at all, so mass-assignment
  role escalation (`{"role": "administrator"}` at signup) was **already
  impossible** — there's no attribute for it to bind to. Verified with a
  new explicit test (Phase 30) rather than assumed.
- `AuthService.register()` defaults every self-registration to
  `UserRole.learner` — correct default, but the parameter is not yet
  network-reachable from the public endpoint anyway (see above), so the
  default was never actually exercised by an attacker path. Kept as
  defense in depth.
- Login correctly returns a generic "Incorrect email or password" for
  both a missing user and a wrong password (no user enumeration), and
  separately rejects deactivated accounts. This is solid and preserved
  unchanged.
- **Gap:** no login rate limiting existed at all (Phase 24).

## 4. `get_current_user` dependency — `app/services/auth_dependency.py`

**Classification: REAL for authentication; no authorization layer existed.**

- Correctly requires `Authorization: Bearer <token>`, decodes it, and
  re-fetches the user from PostgreSQL (so a deactivated/deleted user
  fails immediately, not just at token expiry).
- **Gap:** there was no `require_role` / `require_any_role` /
  permission-dependency layer anywhere in the codebase — every router
  that needed anything beyond "is logged in" would have had to write
  `if current_user["role"] == "..."` inline, scattered per-route. Sprint
  4 adds the centralized RBAC layer this depends on.

## 5. Roles — `app/database/models.py::UserRole`

**Classification: PARTIAL (schema REAL, enforcement STUB).**

- The `UserRole` enum (`learner`, `instructor`, `accessibility_trainer`,
  `administrator`) already existed as a real Postgres enum column on
  `users.role`, added in Sprint 3 specifically so "Sprint 4's RBAC has a
  real column to authorize against" (see the model's own docstring).
- However, **only `learner` was ever checked or used** anywhere in the
  application. `instructor`/`accessibility_trainer`/`administrator` had
  no route, dependency, or UI that treated them differently from a
  learner. This is exactly the STUB Sprint 4 fills in with Phases 2–3,
  17–19.

## 6. Object-level (ownership) authorization

**Classification: REAL, already correct, previously undocumented.**

- Every protected route (`/progress/dashboard`, `/practice/*`,
  `/reports/*`, `/lessons/{id}/view`) already scopes every database
  query to `current_user["id"]` taken from the verified JWT — **none of
  them accept a `user_id` from the request body/query/path and trust
  it.** There is no existing ownership-bypass vulnerability to fix here.
- This audit calls it out explicitly (rather than silently assuming it)
  because Phase 16 of the sprint brief specifically warns not to assume
  this — it was verified by reading every router, not inferred.

## 7. Frontend auth state — `frontend/src/App.jsx`, `api.js`, `Login.jsx`, `Register.jsx`

**Classification: REAL for a single-page, no-router SPA; PARTIAL for
production token handling.**

- `App.jsx` restores a session on load via `GET /auth/me` if a token is
  in `localStorage`, and gates the whole app behind `user` state — this
  works, but there is no `AuthContext`, so every component that needs
  auth state gets it via prop drilling from `App.jsx`.
- The app has **no client-side router** — `view` is a plain `useState`
  string switch, not URL-addressable routes — so there were no "protected
  routes" in the traditional sense to audit; the entire app is one
  protected shell once `user` is set.
- **Token storage:** the raw JWT is kept in `localStorage`
  (`signpath_token`). This is a real, working PARTIAL: acceptable for a
  short-lived access token but explicitly the wrong place for a
  long-lived refresh token, which Sprint 3/4 never had reason to add
  until now. Sprint 4's refresh token is **never** put in
  `localStorage` — see `docs/authentication_architecture.md` §Token
  Storage Strategy for the chosen design and why.

## 8. Database migrations — `backend/alembic/versions/`

**Classification: REAL.** Two real, applied migrations
(`9a23357e39e9_initial_schema`, `2dda9ea398bf_add_course_learning_objectives`)
already create `users` with `role`/`is_active`/`password_hash`. Sprint 4
adds new forward migrations only (refresh sessions, staff↔learner
assignments) — no existing migration is edited or reverted.

## 9. Existing test suite — `backend/tests/`

**Classification: REAL.** 102 tests across 17 files, all passing once
the local Postgres dev/test databases were created, migrated, and
seeded (`alembic upgrade head` + `scripts/seed_courses.py` against
both `signpath_dev` and `signpath_test`) and `httpx` was installed
(required by Starlette's `TestClient`, missing from
`requirements.txt`). No functional regression existed prior to Sprint
4 — this was purely an environment setup gap, now resolved, and is the
verified baseline every Sprint 4 change is checked against.

## Summary table

| Area                              | Classification        |
|------------------------------------|------------------------|
| Password hashing                  | REAL (upgrading algorithm) |
| JWT issuance/validation           | REAL (adding refresh/jti/scope trim) |
| Registration                      | REAL                   |
| Login                             | REAL (adding rate limiting) |
| `get_current_user`                | REAL                   |
| RBAC / role enforcement           | STUB (schema real, logic absent) |
| Object-level ownership checks     | REAL (already correct) |
| Refresh tokens / logout revocation| UNUSED (did not exist) |
| Frontend auth state               | REAL (PARTIAL: no context, no router) |
| Token storage                     | PARTIAL (fine for access token only) |
| Admin bootstrap                   | UNUSED (did not exist) |
| Rate limiting                     | UNUSED (did not exist) |
| Security event logging            | PARTIAL (login success/failure only) |

No hardcoded credentials, no stub/fake authentication, and no
plaintext password storage were found anywhere in the audited code.
