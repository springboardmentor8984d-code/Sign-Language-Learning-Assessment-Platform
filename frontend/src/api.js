// Relative by default (works via Vite's dev proxy, or when served by
// FastAPI directly, same-origin). Set VITE_API_BASE_URL only if the
// frontend is ever deployed on a different origin than the backend.
const BASE = import.meta.env.VITE_API_BASE_URL || "";

// Sprint 4 / Phase 21 (token storage strategy):
//
// - The REFRESH token is never touched by this file at all. It lives in
//   an HttpOnly cookie set by the backend (see backend/app/api/auth.py
//   ::_set_refresh_cookie) - JavaScript cannot read it, and it is never
//   written to localStorage.
// - The ACCESS token is kept in memory only (this module-level
//   variable, mirrored into AuthContext's React state for components
//   that need to re-render on change) - also never localStorage. It is
//   intentionally lost on a hard page refresh; AuthContext silently
//   calls /auth/refresh on startup (which succeeds off the HttpOnly
//   cookie) to get a new one, so the user experience is unaffected.
//
// This is a deliberate change from Sprint 1-3, which kept the access
// token in localStorage - see docs/authentication_audit.md §7 and
// docs/authentication_architecture.md §Token Storage Strategy for why.
let accessToken = null;

export function getAccessToken() {
  return accessToken;
}

export function setAccessToken(token) {
  accessToken = token || null;
}

let refreshPromise = null;

async function doRefresh() {
  const res = await fetch(BASE + "/auth/refresh", {
    method: "POST",
    credentials: "include", // sends the HttpOnly refresh cookie
    headers: { "Content-Type": "application/json" },
    body: "{}",
  });
  if (!res.ok) {
    setAccessToken(null);
    throw new Error("Session expired. Please log in again.");
  }
  const body = await res.json();
  setAccessToken(body.access_token);
  return body;
}

// Sprint 4: a single in-flight refresh is shared by any requests that
// hit a 401 concurrently, instead of each firing its own /auth/refresh
// call (which would otherwise race the token-rotation on the backend
// and needlessly invalidate one of them).
export function refreshSession() {
  if (!refreshPromise) {
    refreshPromise = doRefresh().finally(() => {
      refreshPromise = null;
    });
  }
  return refreshPromise;
}

async function rawRequest(path, opts) {
  const headers = opts.headers ? { ...opts.headers } : {};
  if (accessToken) headers["Authorization"] = `Bearer ${accessToken}`;
  return fetch(BASE + path, { ...opts, headers, credentials: "include" });
}

async function _withAuthRetry(path, opts) {
  let res = await rawRequest(path, opts);
  if (res.status === 401 && path !== "/auth/refresh" && path !== "/auth/login") {
    try {
      await refreshSession();
      res = await rawRequest(path, opts);
    } catch (_) {
      // Refresh itself failed - fall through, let the caller handle the 401.
    }
  }
  return res;
}

export async function api(path, opts = {}, { retryOn401 = true } = {}) {
  const res = retryOn401 ? await _withAuthRetry(path, opts) : await rawRequest(path, opts);

  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch (_) {
      /* no JSON body */
    }
    const err = new Error(detail);
    err.status = res.status;
    throw err;
  }
  if (res.status === 204) return null;
  return res.json();
}

// Sprint 8 / Phase 31: binary (PDF) responses - e.g. certificate
// download - need the same in-memory bearer token + 401-retry-once
// behavior as api(), but must return a Blob instead of parsing JSON.
export async function apiBlob(path, opts = {}) {
  const res = await _withAuthRetry(path, opts);
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch (_) {
      /* no JSON body */
    }
    const err = new Error(detail);
    err.status = res.status;
    throw err;
  }
  return res.blob();
}
