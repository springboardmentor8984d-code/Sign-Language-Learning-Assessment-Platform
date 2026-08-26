"use client";
// lib/AuthContext.tsx

import { createContext, useContext, useEffect, useState, ReactNode } from "react";
import type { User } from "./types";
import { getToken, clearToken, getMe, loginUser, registerUser } from "./api";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  register: (username: string, password: string) => Promise<void>;
  logout: () => void;
  refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  // Used on initial app load / route changes - checks whatever token is
  // already in storage. Failures here are expected (e.g. no token yet,
  // or an expired token) so they are handled silently.
  async function refreshUser() {
    if (!getToken()) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await getMe();
      setUser(me);
    } catch {
      clearToken();
      setUser(null);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refreshUser();
  }, []);

  // Used right after a user submits the login form. Unlike refreshUser(),
  // failures here must NOT be swallowed - if getMe() fails immediately
  // after a successful login, the login page needs to know about it so
  // it can show an error instead of redirecting to a protected page
  // with user still null (which was causing an infinite login loop).
  async function login(username: string, password: string) {
    setLoading(true);
    await loginUser(username, password);
    try {
      const me = await getMe();
      setUser(me);
    } catch (err) {
      clearToken();
      setUser(null);
      throw new Error(
        "Logged in, but could not verify your session. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }

  async function register(username: string, password: string) {
    await registerUser(username, password);
    await login(username, password);
  }

  function logout() {
    clearToken();
    setUser(null);
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within an AuthProvider");
  return ctx;
}
