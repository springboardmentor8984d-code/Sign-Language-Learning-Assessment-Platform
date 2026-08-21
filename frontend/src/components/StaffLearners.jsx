import { useEffect, useState } from "react";
import { api } from "../api.js";

/**
 * StaffLearners.jsx
 * -------------------
 * Sprint 4 / Phase 17-18: minimal Instructor/Accessibility Trainer view
 * - lists the learners currently assigned to the logged-in staff user
 * and lets them drill into one learner's progress. Deliberately small:
 * the sprint brief explicitly excludes "full instructor dashboard UI" /
 * "full trainer dashboard UI" from this sprint. The real deliverable is
 * the backend object-level authorization this view exercises
 * (GET /staff/learners, GET /staff/learners/{id}/progress) - an
 * unassigned learner_id correctly comes back 403 from the API.
 */
export default function StaffLearners({ showToast }) {
  const [learnerIds, setLearnerIds] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState(null);
  const [progress, setProgress] = useState(null);

  useEffect(() => {
    api("/staff/learners")
      .then((res) => setLearnerIds(res.learner_ids))
      .catch((err) => showToast?.(err.message, "error"))
      .finally(() => setLoading(false));
  }, []);

  async function viewProgress(learnerId) {
    setSelected(learnerId);
    setProgress(null);
    try {
      const res = await api(`/staff/learners/${learnerId}/progress`);
      setProgress(res);
    } catch (err) {
      showToast?.(err.message, "error");
    }
  }

  if (loading) return <div className="content" style={{ padding: 32 }}>Loading assigned learners…</div>;

  return (
    <div className="content" style={{ padding: 32 }}>
      <h2>My Learners</h2>
      {learnerIds.length === 0 ? (
        <p>No learners are currently assigned to you. An administrator can create an assignment.</p>
      ) : (
        <ul>
          {learnerIds.map((id) => (
            <li key={id}>
              <button className="link-btn" onClick={() => viewProgress(id)}>
                {id}
              </button>
            </li>
          ))}
        </ul>
      )}

      {selected && (
        <div style={{ marginTop: 24 }}>
          <h3>Progress for {selected}</h3>
          <pre style={{ whiteSpace: "pre-wrap" }}>{progress ? JSON.stringify(progress, null, 2) : "Loading…"}</pre>
        </div>
      )}
    </div>
  );
}
