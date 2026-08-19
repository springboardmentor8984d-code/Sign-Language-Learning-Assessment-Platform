import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import RoleTileSelector from "../components/RoleTileSelector";
import { dashboardPathForRole, roleByValue } from "../config/roles";

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [selectedRole, setSelectedRole] = useState("learner");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const describeError = (err) => {
    if (err?.response?.data?.detail) return err.response.data.detail;
    if (err?.response) return "Something went wrong. Please try again.";
    if (err?.request) return "Could not connect to the server. Please check your connection and try again.";
    return "Could not create your account. Please try again.";
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");

    if (fullName.trim().length < 2) {
      setError("Please enter your full name.");
      return;
    }
    if (!/^\S+@\S+\.\S+$/.test(email)) {
      setError("Please enter a valid email address.");
      return;
    }
    if (password.length < 6) {
      setError("Password must be at least 6 characters.");
      return;
    }

    setLoading(true);
    try {
      const user = await register(fullName, email, password, selectedRole);
      navigate(dashboardPathForRole(user.role));
    } catch (err) {
      setError(describeError(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-shell">
        <aside className="auth-side">
          <div className="flex items-center gap-3 mb-10">
            <div className="auth-badge text-2xl">🤟</div>
            <div>
              <p className="text-xl font-bold leading-tight">SignSpeak</p>
              <p className="text-xs uppercase tracking-[0.18em] text-cyan-100/80">Create account</p>
            </div>
          </div>

          <div className="mb-6">
            <span className="auth-chip">New profile</span>
          </div>

          <h2 className="text-3xl font-bold leading-tight text-white">
            Start your learning journey with a professional profile.
          </h2>
          <p className="mt-4 text-base text-slate-200">
            Create a secure account tailored to your role, unlock the right learning tools, and begin building practical sign language skills.
          </p>

          <div className="auth-checklist">
            {[
              "Secure role-based access",
              "Personalized progress tracking",
              "Custom dashboards for learning or teaching",
            ].map((item) => (
              <div key={item} className="auth-check-item">
                <span className="auth-check-dot" />
                <span>{item}</span>
              </div>
            ))}
          </div>

          <div className="mt-10 rounded-2xl border border-white/10 bg-white/5 p-4 backdrop-blur-sm">
            <p className="text-xs uppercase tracking-[0.2em] text-cyan-100/80">Why join</p>
            <p className="mt-2 text-lg font-semibold text-white">A clearer path to skill mastery and measurable learning outcomes.</p>
          </div>
        </aside>

        <main className="auth-main">
          <div className="mb-8">
            <p className="text-sm font-semibold uppercase tracking-[0.18em] text-slate-500">Create profile</p>
            <h1 className="mt-2 text-3xl font-bold text-slate-900">Sign up</h1>
          </div>

          <div className="mb-6">
            <p className="mb-3 text-xs font-bold uppercase tracking-[0.16em] text-slate-500">I am signing up as</p>
            <RoleTileSelector selectedRole={selectedRole} onSelect={setSelectedRole} />
          </div>

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label className="mb-2 block text-sm font-medium text-slate-700">Full Name</label>
              <input
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="form-input"
                placeholder="Jane Doe"
                autoComplete="name"
              />
            </div>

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
                placeholder="At least 6 characters"
                autoComplete="new-password"
              />
            </div>

            {error && (
              <div className="rounded-xl border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-600">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-gradient-to-r from-brand-600 to-brand-700 px-4 py-3 text-sm font-semibold text-white shadow-lg shadow-brand-600/20 transition hover:from-brand-700 hover:to-brand-800 disabled:cursor-not-allowed disabled:opacity-70"
            >
              {loading ? "Creating account..." : `Create ${roleByValue(selectedRole).label} account`}
            </button>

            <p className="pt-1 text-center text-sm text-slate-500">
              Already have an account?{" "}
              <Link to="/login" className="font-semibold text-brand-700 hover:text-brand-800 hover:underline">
                Log in
              </Link>
            </p>
          </form>
        </main>
      </div>
    </div>
  );
}
