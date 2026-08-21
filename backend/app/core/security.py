"""
security.py
--------------
Sprint 4 / Phases 4, 7, 8: every low-level cryptographic primitive used
by authentication lives here - password hashing, JWT access tokens, and
opaque refresh token generation/hashing. Services (`auth_service.py`)
call these functions; nothing else in the app should touch `jwt`,
`passlib`, or `hashlib` directly, so there is exactly one place that
knows how a password or token is actually protected.

Password hashing (Phase 4)
---------------------------
Sprint 1-3 used `hashlib.pbkdf2_hmac` with a random salt - a real,
salted, iterated hash, just not the memory-hard algorithm Sprint 4
prefers. Rather than force a breaking migration (which would either
invalidate every existing user's password or require storing plaintext
during a migration window - both unacceptable), this module:

  1. Hashes every NEW password with Argon2id (via passlib).
  2. Still correctly VERIFIES existing Sprint 1-3 PBKDF2 hashes
     (format: "<salt>$<hex digest>", detected by the presence of
     exactly one "$" and no "$argon2" prefix).
  3. Transparently re-hashes a user's password to Argon2id the next
     time they successfully log in with their existing password - a
     standard "upgrade on next successful login" strategy. No one is
     forced to reset their password, and every account is on Argon2id
     within one login cycle after this deploys.

See docs/authentication_architecture.md §Password Hashing Migration.
"""

import hashlib
import logging
import secrets
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from passlib.context import CryptContext

from app.core.config import get_secret_key, settings

logger = logging.getLogger(__name__)

JWT_ALGORITHM = "HS256"

# Argon2id for all new hashes. bcrypt kept out of the scheme list on
# purpose - Argon2id alone is sufficient and keeps the dependency
# surface small; passlib is still used (rather than the raw argon2-cffi
# API) so a second/alternate scheme could be added later without
# touching call sites.
_pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")

_PBKDF2_ITERATIONS = 260_000  # unchanged from Sprint 1-3, for verifying legacy hashes only


# ---------------------------------------------------------------------
# Password hashing
# ---------------------------------------------------------------------

def hash_password(password: str) -> str:
    """Always produces a new Argon2id hash. Never used to verify - see verify_password()."""
    return _pwd_context.hash(password)


def _is_legacy_pbkdf2_hash(stored_hash: str) -> bool:
    return not stored_hash.startswith("$argon2") and stored_hash.count("$") == 1


def _verify_legacy_pbkdf2(password: str, stored_hash: str) -> bool:
    salt, _ = stored_hash.split("$", 1)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), _PBKDF2_ITERATIONS)
    candidate = f"{salt}${digest.hex()}"
    return secrets.compare_digest(candidate, stored_hash)


def verify_password(password: str, stored_hash: str) -> tuple[bool, str | None]:
    """
    Verifies a password against either an Argon2id hash or a legacy
    Sprint 1-3 PBKDF2 hash.

    Returns (is_valid, new_hash_to_persist). `new_hash_to_persist` is
    non-None only when the password was correct AND it was still on the
    legacy scheme - the caller (AuthService.authenticate) persists this
    as a transparent upgrade-on-login. Never triggers on a wrong
    password, so a failed login attempt cannot be used to force
    unnecessary re-hashing.
    """
    if _is_legacy_pbkdf2_hash(stored_hash):
        if not _verify_legacy_pbkdf2(password, stored_hash):
            return False, None
        return True, hash_password(password)

    try:
        is_valid = _pwd_context.verify(password, stored_hash)
    except ValueError:
        # Not a recognizable hash of any known scheme - never treat as valid.
        logger.warning("Password verification hit an unrecognized hash format.")
        return False, None

    if is_valid and _pwd_context.needs_update(stored_hash):
        return True, hash_password(password)
    return is_valid, None


# ---------------------------------------------------------------------
# JWT access tokens (Phase 7)
# ---------------------------------------------------------------------

def create_access_token(*, user_id: str, role: str) -> tuple[str, datetime]:
    """
    Minimal claims only, per Phase 7: sub, role, iat, exp, jti. No
    email, no password/hash, no profile data - anything else needed by
    a route is fetched from the database via `sub`, not trusted from
    the token body.
    """
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": user_id,
        "role": role,
        "iat": now,
        "exp": expires_at,
        "jti": uuid.uuid4().hex,
    }
    token = jwt.encode(payload, get_secret_key(), algorithm=JWT_ALGORITHM)
    return token, expires_at


class TokenError(Exception):
    pass


def decode_access_token(token: str) -> dict:
    try:
        return jwt.decode(token, get_secret_key(), algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise TokenError("Token has expired. Please log in again.")
    except jwt.InvalidTokenError:
        raise TokenError("Invalid authentication token.")


# ---------------------------------------------------------------------
# Refresh tokens (Phase 8-9)
# ---------------------------------------------------------------------
# Opaque, high-entropy random strings - NOT JWTs. The client only ever
# sees the raw token once (at issuance); the database stores only its
# SHA-256 hash, so a leaked database dump can't be replayed as valid
# refresh tokens. See docs/authentication_architecture.md §Refresh
# Token Strategy for why opaque-and-hashed was chosen over a second JWT.

def generate_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode()).hexdigest()


# ---------------------------------------------------------------------
# Certificates (Sprint 8 / Phase 22-23)
# ---------------------------------------------------------------------
# Two DIFFERENT strings, serving different roles - never reused for
# each other's purpose:
#
#   certificate_number - a human-shareable, professional-looking
#   identifier ("SLP-2026-A1B2C3D4"). Fine to print on the PDF, say out
#   loud, put on a resume/LinkedIn post. NOT security-sensitive by
#   itself (see docs/certification.md §Certificate Number) - it does
#   not grant access to anything; verification requires the separate
#   verification_code below.
#
#   verification_code - the actual lookup secret for
#   GET /certificates/verify/{verification_code}. Generated with
#   `secrets.token_urlsafe` (cryptographically secure OS randomness),
#   NEVER `random.randint()`/`uuid.uuid4()`-as-a-guessable-sequence.
#   192 bits of entropy (32 raw bytes) - astronomically infeasible to
#   guess by brute force, and deliberately longer than the refresh
#   token above since this value may be embedded in a long-lived QR
#   code / printed PDF rather than a short-lived session artifact.

def generate_certificate_number(year: int) -> str:
    """Format: SLP-<year>-<8 uppercase alphanumeric chars>. The random
    suffix (not a sequential counter) means a still-in-progress batch
    of certificates never leaks how many have been issued via
    'CERT-1042'-style enumeration."""
    suffix = secrets.token_hex(4).upper()  # 8 hex chars = 32 bits - collision-safe combined with the uniqueness constraint + retry loop in CertificationService
    return f"SLP-{year}-{suffix}"


def generate_verification_code() -> str:
    return secrets.token_urlsafe(32)
