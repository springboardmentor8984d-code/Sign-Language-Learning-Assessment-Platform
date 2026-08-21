"""
rate_limiter.py
------------------
Sprint 4 / Phase 24: login attempt rate limiting.

This is an in-memory, single-process, fixed-window limiter keyed by
"identity being attacked" (the submitted email, lowercased) rather than
by IP - keyed-by-email stops credential stuffing against one account
regardless of how many source IPs are used, which is the more common
real attack shape for login endpoints.

PRODUCTION LIMITATION (explicitly not hidden): this dict lives in a
single Python process's memory. It resets on restart and is NOT shared
across multiple uvicorn workers or multiple machines - a deployment
with >1 worker gives an attacker effectively (limit * worker_count)
attempts, not `LOGIN_RATE_LIMIT_ATTEMPTS`. That is an acceptable,
clearly-documented gap for local/dev and a single-worker deployment.
Production with multiple workers/instances MUST replace this with a
shared store (Redis `INCR` + `EXPIRE` is the standard pattern) - this
class's interface (`is_locked_out`, `record_failure`, `record_success`)
is intentionally small so swapping the implementation later doesn't
require touching AuthService's call sites.
"""

import threading
import time

from app.core.config import settings


class LoginRateLimiter:
    def __init__(self):
        self._lock = threading.Lock()
        self._failures: dict[str, list[float]] = {}

    def _key(self, email: str) -> str:
        return email.strip().lower()

    def is_locked_out(self, email: str) -> bool:
        key = self._key(email)
        window_start = time.monotonic() - settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS
        with self._lock:
            attempts = [t for t in self._failures.get(key, []) if t > window_start]
            self._failures[key] = attempts
            return len(attempts) >= settings.LOGIN_RATE_LIMIT_ATTEMPTS

    def record_failure(self, email: str) -> None:
        key = self._key(email)
        with self._lock:
            self._failures.setdefault(key, []).append(time.monotonic())

    def record_success(self, email: str) -> None:
        key = self._key(email)
        with self._lock:
            self._failures.pop(key, None)


# One shared instance per process - matches the documented single-worker
# scope above.
login_rate_limiter = LoginRateLimiter()
