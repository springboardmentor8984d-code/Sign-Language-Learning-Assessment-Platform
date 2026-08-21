# Sprint 4 — Authentication & Authorization Architecture

## Overview / flow

```
Registration (POST /auth/register)
    -> Argon2id password hash (app/core/security.py)
    -> PostgreSQL `users` row (role=learner, always - see §Role Escalation)
    -> Access token (JWT, 15 min) + Refresh token (opaque, 14 days,
       hashed in `refresh_tokens`) issued together
    -> Refresh token delivered as HttpOnly cookie AND in the JSON body
    -> Access token delivered in the JSON body only
        |
        v
Login (POST /auth/login)
    -> Per-email rate limit check (Phase 24)
    -> Password verify (Argon2id, or legacy PBKDF2 with transparent
       upgrade-on-success)
    -> is_active check
    -> Same token issuance as registration
        |
        v
Protected API request
    -> Authorization: Bearer <access_token> header
    -> get_current_user (HTTPBearer scheme) decodes + re-fetches user
       from PostgreSQL (so a deleted/deactivated user fails immediately)
    -> get_current_active_user additionally requires is_active
    -> require_role / require_any_role / require_staff_access_to_learner
       enforce RBAC + object-level ownership (see rbac_matrix.md)
        |
        v
Access token expires (15 min) -> frontend calls POST /auth/refresh
    -> Refresh token read from HttpOnly cookie (or JSON body for
       non-browser clients)
    -> Validated, ROTATED (old token revoked + linked to new one),
       new access+refresh pair issued
    -> Reuse of an old, already-rotated token => entire session family
       revoked (theft-detection heuristic)
        |
        v
Logout (POST /auth/logout | /auth/logout-all)
    -> Revokes one / all refresh sessions in PostgreSQL
    -> Cookie cleared
    -> NOTE: any access token the client still holds remains valid
       until its own 15-minute expiry - this is an inherent property
       of stateless JWTs, not a bug. A token-denylist would be needed
       to invalidate access tokens immediately; not implemented in
       Sprint 4 (see §Known Limitations).
```

## Password Hashing Migration

- **Sprint 1-3:** `hashlib.pbkdf2_hmac("sha256", ..., 260_000 iterations)`
  with a random salt, stored as `"<salt>$<hex digest>"`. A real, salted,
  iterated hash - not insecure, just not the memory-hard algorithm
  Sprint 4 targets.
- **Sprint 4:** Argon2id via `passlib`, for every *new* password hash.
- **Migration strategy (no forced resets, no downtime):**
  `verify_password()` detects which scheme a stored hash uses (no `$`
  prefix ambiguity - Argon2id hashes always start with `$argon2`,
  PBKDF2 hashes never do) and verifies against the matching algorithm.
  On a **successful** login/verify against a legacy PBKDF2 hash, the
  caller (`AuthService.authenticate`) immediately re-hashes the
  password with Argon2id and persists it - "upgrade on next successful
  login." A wrong password never triggers a re-hash. Every account
  converges to Argon2id within one login cycle after this deploys,
  with zero forced password resets and zero plaintext-password
  handling during the transition.

## JWT Strategy (access tokens)

- Algorithm: `HS256`, secret from `SECRET_KEY` (env-configured; startup
  fails loudly if `APP_ENV=production` and `SECRET_KEY` is still the
  dev default - unchanged from Sprint 1-3, see `app/core/config.py`).
- Claims: `sub` (user id), `role`, `iat`, `exp`, `jti`. Deliberately
  **excludes** `email` and anything else - a route needing more than
  id/role fetches it from PostgreSQL via `sub`. This also means a
  display-name/email change takes effect immediately on the next
  request rather than only after the token naturally expires.
- Lifetime: **15 minutes** (`ACCESS_TOKEN_EXPIRE_MINUTES`), short
  specifically so that logout/deactivation/role-change propagate to a
  bearer of an already-issued token within a bounded, short window even
  without a denylist.

## Refresh Token Strategy

**Chosen design: opaque, random tokens, hashed in PostgreSQL** (not a
second JWT).

Why opaque-and-hashed over a second (longer-lived) JWT:
- A stateless refresh JWT can't be individually revoked without adding
  a server-side denylist anyway - at which point you have server-side
  state either way, so there's no statelessness benefit left to justify
  the added complexity of two JWT formats.
- An opaque token stored **hashed** (SHA-256) means a stolen database
  dump cannot be replayed as valid refresh tokens - the attacker would
  need the raw token, which only ever existed in the original HTTP
  response/cookie.
- A real row per session gives natural support for the exact lifecycle
  Sprint 4 requires: `expires_at`, `revoked_at`, `last_used_at`, and a
  `replaced_by_id` chain for rotation - all just columns, no JWT-claim
  gymnastics.

**Rotation:** every use of a refresh token issues a brand-new one and
immediately revokes the old one, linking old -> new via
`replaced_by_id`. **Reuse detection:** if an already-revoked refresh
token is presented again, that's treated as a signal the token was
stolen and replayed by an attacker after the legitimate rotation
already happened - the *entire* session family for that user is
revoked defensively (`AuthService.refresh`, tested in
`test_refresh_reuse_revokes_the_rotated_successor_too`).

## Token Storage Strategy (frontend)

- **Refresh token:** HttpOnly cookie, `Secure` forced on whenever
  `APP_ENV=production`, `SameSite=Lax`, scoped to `path=/auth`. Never
  touched by frontend JavaScript, never in `localStorage`.
- **Access token:** kept in memory only (a module-level variable in
  `frontend/src/api.js`, mirrored into `AuthContext` state for
  re-renders). **Not** persisted to `localStorage` (a change from
  Sprint 1-3 - see `docs/authentication_audit.md` §7). Lost on a hard
  page refresh by design; `AuthProvider` calls `/auth/refresh` silently
  on mount, which succeeds off the HttpOnly cookie and restores the
  session with no visible interruption to the user.
- A JSON-body `refresh_token` is still accepted by `/auth/refresh` and
  `/auth/logout` (and takes priority over the cookie when explicitly
  provided) purely for non-browser API consumers, Swagger's "try it
  out", and the automated test suite - the shipped browser frontend
  never populates it.

## Rate Limiting

In-memory, per-email, fixed-window limiter
(`app/services/rate_limiter.py`): 5 failed attempts / 5 minutes by
default. **Explicitly documented limitation:** this lives in one
Python process's memory - it does not share state across multiple
uvicorn workers or multiple machines, so a multi-worker production
deployment effectively multiplies the limit by worker count. Production
with more than one worker/instance **must** replace this with a shared
store (Redis `INCR`+`EXPIRE` is the standard pattern); the limiter's
three-method interface (`is_locked_out`/`record_failure`/`record_success`)
was kept intentionally small so swapping the implementation later
doesn't require touching call sites in `api/auth.py`.

## Logout / Revocation Behavior

- `POST /auth/logout` revokes exactly the one refresh session presented.
- `POST /auth/logout-all` revokes every refresh session for the caller.
- Both clear the refresh cookie.
- Neither invalidates an access token the client already holds before
  it naturally expires (max 15 minutes) - a stateless-JWT property that
  is deliberately not hidden. A token denylist (e.g. `jti` blacklist in
  Redis, checked on every request) would close this gap and is a
  reasonable Sprint 5 addition if a shorter "immediate" cutoff is ever
  required (Phase 24's Redis note applies here too).

## Password Change Behavior

`POST /auth/change-password` requires the current password, then
**revokes every existing refresh session** for the account (not just
future ones) - a device/session established before the change cannot
continue silently. The user is not signed out of their *current*
request (the access token they're using for this very call remains
valid until its own expiry), but any refresh attempt from any session,
including their own other tabs/devices, will now fail and require a
fresh login.

## Account Deactivation Behavior

Setting `is_active=false` (via `PATCH /admin/users/{id}/status`):
- Immediately revokes all of that user's refresh sessions.
- `get_current_active_user` re-checks `is_active` on every request, so
  an already-issued access token also stops working on its very next
  use, not just at its natural expiry - unlike logout, deactivation
  effectively is closed off promptly.
- Blocks all future logins (`AuthService.authenticate` explicitly checks
  `is_active`).

## Role Model

Single `UserRole` enum (`learner`, `instructor`, `accessibility_trainer`,
`administrator`), defined once in `app/database/models.py` and reused
verbatim everywhere: the Postgres enum column, every Pydantic schema
that carries a role, the JWT `role` claim, `require_role`/`require_any_role`,
and the frontend's `user.role` string values. No role is ever
represented as a raw, independently-spelled string anywhere else in the
codebase.

## Role Escalation Prevention

`UserRegister` (the schema bound to the public `POST /auth/register`
endpoint) has **no `role` field at all** - not a field that's validated
and rejected, but an attribute that doesn't exist on the model, so
Pydantic silently drops any `role` key in the submitted JSON. Public
registration is therefore structurally unable to create anything but a
learner; see `test_public_registration_cannot_create_administrator`.
Similarly, `ProfileUpdateRequest` (the schema for `PATCH /profile`) has
no `role`/`password_hash`/`is_active` fields, so a learner cannot
smuggle a promotion through their own profile update either.

## Assignment Model (Instructor / Accessibility Trainer <-> Learner)

A single `StaffLearnerAssignment` table (`staff_user_id`,
`learner_user_id`, `is_active`) is shared by both the Instructor and
Accessibility Trainer roles rather than two near-identical tables. The
relationship being modeled - "this staff user may view that learner's
data" - is identical for both roles; the distinction between the two
roles that actually matters (whatever future permission eventually
needs to tell them apart) already lives on `User.role` and is checked
separately, so a second, structurally-identical table would only
duplicate the same query logic. Administrators bypass the assignment
check entirely (platform-wide access via the existing admin role).

## Object-Level Authorization

Every learner-facing route (`/progress/*`, `/practice/*`, `/reports/*`,
`/profile`) scopes its query to `current_user["id"]` taken from the
verified JWT - none of them accept a `user_id` from the request body,
query string, or path and trust it (verified in
`docs/authentication_audit.md` §6, this was already true before Sprint
4 and remains true). New Sprint 4 staff routes
(`/staff/learners/{learner_id}/progress`) add the equivalent check for
instructor/trainer access via `require_staff_access_to_learner`, which
403s an authenticated-but-unassigned staff user rather than returning
another learner's data.

## Known Limitations (carried forward intentionally, not oversights)

- **Access token revocation is not immediate on logout** - see
  §Logout/Revocation Behavior. Mitigated by a short (15 min) access
  token lifetime.
- **Rate limiting is single-process** - see §Rate Limiting. Documented
  Redis requirement for multi-worker production.
- **No external OAuth ("Login with Google") was added.** The sprint
  brief explicitly distinguishes FastAPI's OAuth2-compatible
  bearer-token architecture (which this sprint builds) from third-party
  "Login with Google" OAuth (which requires real, externally-issued
  client credentials that were not provided and must never be
  invented). The bearer-token design here is a reasonable seam for
  adding a provider later - a Google login would ultimately still just
  need to reach the same `AuthService.issue_token_pair` this design
  already centralizes.
