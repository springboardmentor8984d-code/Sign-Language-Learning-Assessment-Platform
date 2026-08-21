import { useEffect, useState } from "react";
import { api } from "../api.js";
import { LoadingState, ErrorState, EmptyState } from "./shared/Widgets.jsx";

export default function AdminAssignments({ showToast }) {
  const [assignments, setAssignments] = useState(null);
  const [users, setUsers] = useState(null);
  const [staffId, setStaffId] = useState("");
  const [learnerId, setLearnerId] = useState("");
  const [error, setError] = useState(null);

  function load() {
    setError(null);
    api("/admin/assignments").then(setAssignments).catch(setError);
    api("/admin/users?page_size=200").then((res) => setUsers(res.users)).catch(() => {});
  }

  useEffect(load, []);

  async function createAssignment() {
    if (!staffId || !learnerId) return;
    try {
      await api("/admin/assignments", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ staff_user_id: staffId, learner_user_id: learnerId }),
      });
      showToast?.("Assignment created.");
      setStaffId("");
      setLearnerId("");
      load();
    } catch (e) {
      showToast?.(e.message, true);
    }
  }

  async function removeAssignment(a) {
    try {
      await api("/admin/assignments", {
        method: "DELETE",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ staff_user_id: a.staff_user_id, learner_user_id: a.learner_user_id }),
      });
      showToast?.("Assignment removed.");
      load();
    } catch (e) {
      showToast?.(e.message, true);
    }
  }

  if (error) return <ErrorState error={error} onRetry={load} />;
  if (!assignments || !users) return <LoadingState />;

  const staff = users.filter((u) => u.role === "instructor" || u.role === "accessibility_trainer");
  const learners = users.filter((u) => u.role === "learner");

  return (
    <div>
      <div className="card">
        <div className="stat-label">Create Assignment</div>
        <div className="action-row" style={{ marginTop: 10 }}>
          <select className="text-input" value={staffId} onChange={(e) => setStaffId(e.target.value)}>
            <option value="">Select staff…</option>
            {staff.map((s) => <option key={s.id} value={s.id}>{s.name} ({s.role})</option>)}
          </select>
          <select className="text-input" value={learnerId} onChange={(e) => setLearnerId(e.target.value)}>
            <option value="">Select learner…</option>
            {learners.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
          </select>
          <button className="btn btn-primary" onClick={createAssignment}>Assign</button>
        </div>
      </div>

      <div className="section-title" style={{ marginTop: 20 }}>Current Assignments</div>
      {assignments.length === 0 ? (
        <EmptyState message="No assignments yet." />
      ) : (
        assignments.map((a) => (
          <div key={a.id} className="card lesson-card">
            <div>
              <strong>{a.staff_name}</strong> ({a.staff_role}) → {a.learner_name}
            </div>
            <button className="btn btn-outline" onClick={() => removeAssignment(a)}>Remove</button>
          </div>
        ))
      )}
    </div>
  );
}
