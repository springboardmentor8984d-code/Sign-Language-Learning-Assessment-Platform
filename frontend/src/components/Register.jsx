import { useState } from "react";
import { useAuth } from "../context/AuthContext.jsx";

export default function Register({ goToLogin }) {
  const { register } = useAuth();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await register(name, email, password);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-shell">
      <div className="auth-card">
        <div className="brand" style={{ marginBottom: 6 }}>
          <span className="brand-mark">◈</span>
          <span className="brand-name">SignPath</span>
        </div>
        <p className="auth-sub">Create an account to start learning.</p>

        <form onSubmit={handleSubmit}>
          <label className="field-label">Name</label>
          <input className="field" type="text" required value={name} onChange={(e) => setName(e.target.value)} />

          <label className="field-label">Email</label>
          <input className="field" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />

          <label className="field-label">Password</label>
          <input
            className="field"
            type="password"
            required
            minLength={8}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          <p style={{ fontSize: 12, opacity: 0.8, marginTop: 4 }}>
            At least 8 characters, with at least one letter and one number.
          </p>

          {error && <div className="auth-error">{error}</div>}

          <button className="btn btn-accent" style={{ width: "100%", marginTop: 18 }} disabled={loading}>
            {loading ? "Creating account…" : "Register"}
          </button>
        </form>

        <p className="auth-switch">
          Already have an account?{" "}
          <button className="link-btn" onClick={goToLogin}>
            Log in
          </button>
        </p>
      </div>
    </div>
  );
}
