import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import RoleTileSelector from "../components/RoleTileSelector";
import { dashboardPathForRole, roleByValue } from "../config/roles";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();

  const [selectedRole, setSelectedRole] = useState("learner");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(false);

  const describeError = (err) => {
    if (err?.response?.data?.detail) return err.response.data.detail;
    if (err?.response) return "Something went wrong. Please try again.";
    if (err?.request) return "Could not connect to the server. Please check your connection and try again.";
    return "Could not log in. Please try again.";
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setNotice("");

    if (!/^\S+@\S+\.\S+$/.test(email)) {
      setError("Please enter a valid email address.");
      return;
    }
    if (password.length < 1) {
      setError("Please enter your password.");
      return;
    }

    setLoading(true);
    try {
      const user = await login(email, password);
      if (user?.role && user.role !== selectedRole) {
        setNotice(`This account is registered as ${roleByValue(user.role).label}. Redirecting you there...`);
      }
      setTimeout(() => navigate(dashboardPathForRole(user?.role || "learner")), user?.role !== selectedRole ? 900 : 0);
    } catch (err) {
      setError(describeError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      {/* <div className="auth-shell"> */}
        

        <main className="auth-main">
          <div className="mb-8">
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-slate-500">Welcome back</p>
            <h1 className="mt-2 text-3xl font-bold text-slate-900">Log in to your account</h1>
          </div>

          <div className="mb-6">
            <p className="mb-3 text-xs font-bold uppercase tracking-[0.16em] text-slate-500">I am logging in as</p>
            <RoleTileSelector selectedRole={selectedRole} onSelect={setSelectedRole} />
          </div>

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label className="mb-2 block text-sm font-medium text-slate-700">Email</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="form-input"
                placeholder="you@example.com"
                autoComplete="email"
              />
            </div>

            <div>
              <label className="mb-2 block text-sm font-medium text-slate-700">Password</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="form-input"
                placeholder="••••••••"
                autoComplete="current-password"
              />
            </div>

            {error && (
              <div className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-600">
                {error}
              </div>
            )}
            {notice && (
              <div className="rounded-xl border border-cyan-200 bg-cyan-50 px-3 py-2 text-sm text-cyan-700">
                {notice}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-gradient-to-r from-brand-600 to-brand-700 px-4 py-3 text-sm font-semibold text-white shadow-lg shadow-brand-600/20 transition hover:from-brand-700 hover:to-brand-800 disabled:cursor-not-allowed disabled:opacity-70"
            >
              {loading ? "Logging in..." : `Log in as ${roleByValue(selectedRole).label}`}
            </button>

            <p className="pt-1 text-center text-sm text-slate-500">
              Don&apos;t have an account?{" "}
              <Link to="/register" className="font-semibold text-brand-700 hover:text-brand-800 hover:underline">
                Sign up
              </Link>
            </p>
          </form>
        </main>
      </div>
    //</div>
  );
}
