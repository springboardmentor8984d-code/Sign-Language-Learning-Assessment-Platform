import { useAuth } from "../context/AuthContext.jsx";

/**
 * RequireRole.jsx
 * -----------------
 * Sprint 4 / Phase 22: gates a view to specific roles.
 *
 * IMPORTANT (also stated in the sprint brief): this is a UX convenience,
 * not a security boundary. Every backend route this gated view calls
 * independently re-checks the caller's role/ownership via
 * require_role/require_any_role/require_staff_access_to_learner - see
 * app/services/auth_dependency.py. Removing or bypassing this component
 * would only change what the UI shows, never what the API allows.
 */
export default function RequireRole({ allowed, children }) {
  const { role } = useAuth();

  if (!allowed.includes(role)) {
    return (
      <div className="content" style={{ padding: 32 }}>
        <h2>Access restricted</h2>
        <p>Your account role ({role}) doesn't have access to this section.</p>
      </div>
    );
  }

  return children;
}
