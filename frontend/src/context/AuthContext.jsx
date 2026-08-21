import { createContext, useContext, useEffect, useState, useCallback } from "react";
import { api, setAccessToken, refreshSession } from "../api.js";

/**
 * AuthContext.jsx
 * ------------------
 * Sprint 4 / Phase 20: a single place that owns auth state (current
 * user, role, authenticated flag), login/register/logout, and silent
 * token refresh - so components consume `useAuth()` instead of each
 * one reaching into api.js/localStorage directly (Sprint 1-3's
 * App.jsx did this itself with no shared context - see
 * docs/authentication_audit.md §7).
 */

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [checkingSession, setCheckingSession] = useState(true);

  // On first load: no access token exists yet (it's memory-only and this
  // is a fresh page load) - try a silent refresh off the HttpOnly
  // refresh cookie. If it succeeds, the session is restored without the
  // user seeing a login screen; if it fails (no cookie / expired /
  // revoked), we fall through to the login screen.
  useEffect(() => {
    let cancelled = false;
    refreshSession()
      .then(() => api("/auth/me"))
      .then((u) => !cancelled && setUser(u))
      .catch(() => !cancelled && setUser(null))
      .finally(() => !cancelled && setCheckingSession(false));
    return () => {
      cancelled = true;
    };
  }, []);

  const login = useCallback(async (email, password) => {
    const res = await api(
      "/auth/login",
      { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, password }) },
      { retryOn401: false }
    );
    setAccessToken(res.access_token);
    setUser(res.user);
    return res.user;
  }, []);

  const register = useCallback(async (name, email, password) => {
    const res = await api(
      "/auth/register",
      { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name, email, password }) },
      { retryOn401: false }
    );
    setAccessToken(res.access_token);
    setUser(res.user);
    return res.user;
  }, []);

  const logout = useCallback(async () => {
    try {
      await api("/auth/logout", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
    } catch (_) {
      // Even if the network call fails, still clear local state below -
      // the user should never feel "stuck" logged in on their own device.
    }
    setAccessToken(null);
    setUser(null);
  }, []);

  const logoutAll = useCallback(async () => {
    try {
      await api("/auth/logout-all", { method: "POST" });
    } finally {
      setAccessToken(null);
      setUser(null);
    }
  }, []);

  const refreshMe = useCallback(async () => {
    const u = await api("/auth/me");
    setUser(u);
    return u;
  }, []);

  const value = {
    user,
    role: user?.role ?? null,
    isAuthenticated: !!user,
    checkingSession,
    login,
    register,
    logout,
    logoutAll,
    refreshMe,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth() must be used within an <AuthProvider>");
  return ctx;
}
