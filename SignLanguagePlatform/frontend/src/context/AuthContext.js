import React, { createContext, useContext, useEffect, useState } from "react";
import { authApi } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(null);
  const [initializing, setInitializing] = useState(true);

  useEffect(() => {
    const storedToken = localStorage.getItem("slp_token");
    const storedUser = localStorage.getItem("slp_user");
    if (storedToken && storedUser) {
      try {
        setToken(storedToken);
        setUser(JSON.parse(storedUser));
      } catch {
        localStorage.removeItem("slp_token");
        localStorage.removeItem("slp_user");
      }
    }
    setInitializing(false);
  }, []);

  const persistSession = (accessToken, userObj) => {
    localStorage.setItem("slp_token", accessToken);
    localStorage.setItem("slp_user", JSON.stringify(userObj));
    setToken(accessToken);
    setUser(userObj);
  };

  /** Throws on failure -- callers are responsible for catching and
   * showing a friendly message (see Login.js / Register.js). Never
   * lets a raw/unexpected error escape uncaught. */
  const login = async (email, password) => {
    const { data } = await authApi.login({ email, password });
    persistSession(data.access_token, data.user);
    return data.user;
  };

  /** `role` is one of "learner" | "instructor" | "accessibility_trainer" |
   * "admin" -- defaults to "learner" if omitted. */
  const register = async (fullName, email, password, role = "learner") => {
    const { data } = await authApi.register({ full_name: fullName, email, password, role });
    persistSession(data.access_token, data.user);
    return data.user;
  };

  const logout = () => {
    localStorage.removeItem("slp_token");
    localStorage.removeItem("slp_user");
    setToken(null);
    setUser(null);
  };

  const role = user?.role || null;

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        initializing,
        login,
        register,
        logout,
        isAuthenticated: !!token,
        role,
        isLearner: role === "learner",
        isInstructor: role === "instructor",
        isAccessibilityTrainer: role === "accessibility_trainer",
        isAdmin: role === "admin",
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return ctx;
}
