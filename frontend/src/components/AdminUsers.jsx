import { useEffect, useState } from "react";
import { api } from "../api.js";

const ROLES = ["learner", "instructor", "accessibility_trainer", "administrator"];

/**
 * AdminUsers.jsx
 * ----------------
 * Sprint 4 / Phase 15: minimal administrator view over GET /admin/users,
 * PATCH /admin/users/{id}/role, and PATCH /admin/users/{id}/status.
 * Deliberately small - "full admin dashboard UI" is explicitly out of
 * scope for this sprint; this exists to exercise and demonstrate the
 * backend admin endpoints, not to be the final admin experience.
 */
export default function AdminUsers({ showToast }) {
  const [users, setUsers] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);

  function load(p = page) {
    setLoading(true);
    api(`/admin/users?page=${p}&page_size=20`)
      .then((res) => {
        setUsers(res.users);
        setTotal(res.total);
        setPage(res.page);
      })
      .catch((err) => showToast?.(err.message, "error"))
      .finally(() => setLoading(false));
  }

  useEffect(() => load(1), []);

  async function changeRole(userId, role) {
    try {
      await api(`/admin/users/${userId}/role`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ role }),
      });
      showToast?.("Role updated.", "success");
      load();
    } catch (err) {
      showToast?.(err.message, "error");
    }
  }

  async function toggleActive(userId, isActive) {
    try {
      await api(`/admin/users/${userId}/status`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ is_active: !isActive }),
      });
      showToast?.(isActive ? "User deactivated." : "User activated.", "success");
      load();
    } catch (err) {
      showToast?.(err.message, "error");
    }
  }

  if (loading) return <div className="content" style={{ padding: 32 }}>Loading users…</div>;

  return (
    <div className="content" style={{ padding: 32 }}>
      <h2>User Management</h2>
      <p>{total} total users</p>
      <table style={{ width: "100%", borderCollapse: "collapse" }}>
        <thead>
          <tr>
            <th style={{ textAlign: "left" }}>Name</th>
            <th style={{ textAlign: "left" }}>Email</th>
            <th style={{ textAlign: "left" }}>Role</th>
            <th style={{ textAlign: "left" }}>Status</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {users.map((u) => (
            <tr key={u.id}>
              <td>{u.name}</td>
              <td>{u.email}</td>
              <td>
                <select value={u.role} onChange={(e) => changeRole(u.id, e.target.value)}>
                  {ROLES.map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                </select>
              </td>
              <td>{u.is_active ? "Active" : "Deactivated"}</td>
              <td>
                <button className="link-btn" onClick={() => toggleActive(u.id, u.is_active)}>
                  {u.is_active ? "Deactivate" : "Activate"}
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
