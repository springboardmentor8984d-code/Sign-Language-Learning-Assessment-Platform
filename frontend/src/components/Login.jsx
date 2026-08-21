import { useState } from "react";
import { useAuth } from "../context/AuthContext.jsx";

export default function Login({ goToRegister }) {
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await login(email, password);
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
        <p className="auth-sub">Log in to continue practicing.</p>

        <form onSubmit={handleSubmit}>
          <label className="field-label">Email</label>
          <input className="field" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />

          <label className="field-label">Password</label>
          <input
            className="field"
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />

          {error && <div className="auth-error">{error}</div>}

          <button className="btn btn-accent" style={{ width: "100%", marginTop: 18 }} disabled={loading}>
            {loading ? "Logging in…" : "Log In"}
          </button>
        </form>

        <p className="auth-switch">
          No account yet?{" "}
          <button className="link-btn" onClick={goToRegister}>
            Register
          </button>
        </p>
      </div>
    </div>
  );
}
