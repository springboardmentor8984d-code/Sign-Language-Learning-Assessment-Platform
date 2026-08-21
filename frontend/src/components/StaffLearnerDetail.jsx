import { useEffect, useState } from "react";
import { api } from "../api.js";
import { LoadingState, ErrorState, EmptyState } from "./shared/Widgets.jsx";

export default function StaffLearnerDetail({ learnerId, mode, onBack, showToast }) {
  const [overview, setOverview] = useState(null);
  const [needsAttention, setNeedsAttention] = useState(null);
  const [errorPatterns, setErrorPatterns] = useState(null);
  const [recommendations, setRecommendations] = useState(null);
  const [notes, setNotes] = useState(null);
  const [newNote, setNewNote] = useState("");
  const [error, setError] = useState(null);

  function loadAll() {
    setError(null);
    Promise.all([
      api(`/staff/learners/${learnerId}/analytics/overview`),
      api(`/staff/learners/${learnerId}/needs-attention`),
      api(`/staff/learners/${learnerId}/analytics/errors`),
      api(`/staff/learners/${learnerId}/recommendations`),
      api(`/staff/learners/${learnerId}/notes`),
    ])
      .then(([o, na, ep, rec, n]) => {
        setOverview(o);
        setNeedsAttention(na);
        setErrorPatterns(ep.error_patterns || []);
        setRecommendations(rec.recommendations || []);
        setNotes(n);
      })
      .catch(setError);
  }

  useEffect(() => {
    loadAll();
  }, [learnerId]);

  async function submitNote() {
    if (!newNote.trim()) return;
    try {
      await api(`/staff/learners/${learnerId}/notes`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ note: newNote.trim() }),
      });
      setNewNote("");
      const n = await api(`/staff/learners/${learnerId}/notes`);
      setNotes(n);
    } catch (e) {
      showToast?.(e.message, true);
    }
  }

  async function generateReport() {
    try {
      await api(`/staff/learners/${learnerId}/report/export`, { method: "POST" });
      showToast?.("Report exported.");
    } catch (e) {
      showToast?.(e.message, true);
    }
  }

  if (error) return <ErrorState error={error} onRetry={loadAll} />;
  if (!overview) return <LoadingState />;

  const perf = overview.performance_score;

  return (
    <div className="view">
      <button className="btn btn-outline" onClick={onBack} style={{ marginBottom: 18 }}>
        ← Back
      </button>
      <h1 className="page-title">Learner Detail</h1>
      <p className="page-sub">
        {mode === "trainer" ? "Gesture execution and correction analysis." : "Course progress and performance."}
      </p>

      {needsAttention?.needs_attention && (
        <div className="card" style={{ borderLeft: "3px solid var(--coral)" }}>
          <div className="stat-label" style={{ color: "var(--coral)" }}>Needs Attention</div>
          <ul style={{ marginTop: 8, paddingLeft: 20, fontSize: 14 }}>
            {needsAttention.reasons.map((r, i) => <li key={i}>{r}</li>)}
          </ul>
        </div>
      )}

      <div className="card">
        <div className="stat-label">Overall Performance Score</div>
        <div className="stat-value">{perf.overall_score ?? "—"}</div>
        <div style={{ fontSize: 12, color: "var(--muted)" }}>Data quality: {perf.data_quality}</div>
        <div className="action-row" style={{ marginTop: 10, fontSize: 13 }}>
          <span>Gesture Accuracy: <strong className="mono">{perf.components.gesture_accuracy ?? "—"}</strong></span>
          <span>Assessment Performance: <strong className="mono">{perf.components.assessment_performance ?? "—"}</strong></span>
          <span>Lesson Completion: <strong className="mono">{perf.components.lesson_completion ?? "—"}</strong></span>
          <span>Practice Consistency: <strong className="mono">{perf.components.practice_consistency ?? "—"}</strong></span>
          <span>Skill Improvement: <strong className="mono">{perf.components.skill_improvement_rate ?? "—"}</strong></span>
        </div>
      </div>

      {mode === "trainer" ? (
        <>
          <div className="section-title">Recurring Feedback Categories</div>
          {errorPatterns.length === 0 ? (
            <EmptyState message="No recurring gesture issues detected yet." />
          ) : (
            <div className="card">
              {errorPatterns.map((p, i) => (
                <div key={i} className="list-row">
                  <span>{p.error_type.replace(/_/g, " ")} {p.affected_signs?.length ? `(${p.affected_signs.join(", ")})` : ""}</span>
                  <span className="tag">{p.count}× · {p.trend}</span>
                </div>
              ))}
            </div>
          )}
        </>
      ) : (
        <>
          <div className="section-title">Strongest / Weakest Signs</div>
          <div className="action-row" style={{ flexWrap: "wrap" }}>
            <div className="card" style={{ flex: 1, minWidth: 260 }}>
              <div className="stat-label">Strongest</div>
              {overview.strongest_signs.map((s) => (
                <div key={s.sign} className="list-row"><span>{s.sign}</span><span className="tag correct">{Math.round(s.accuracy_rate * 100)}%</span></div>
              ))}
            </div>
            <div className="card" style={{ flex: 1, minWidth: 260 }}>
              <div className="stat-label">Weakest</div>
              {overview.weakest_signs.map((s) => (
                <div key={s.sign} className="list-row"><span>{s.sign}</span><span className="tag incorrect">{Math.round(s.accuracy_rate * 100)}%</span></div>
              ))}
            </div>
          </div>
        </>
      )}

      <div className="section-title">Recommendations (AI-generated)</div>
      {recommendations.length === 0 ? (
        <EmptyState message="No recommendations available yet." />
      ) : (
        <div className="card">
          {recommendations.map((r, i) => (
            <div key={i} className="list-row">
              <span>{r.sign ? `${r.sign} — ` : ""}{r.reason || r.type || "Recommended practice"}</span>
            </div>
          ))}
        </div>
      )}

      <div className="section-title">Staff Notes</div>
      <div className="card">
        <textarea
          className="text-input"
          style={{ width: "100%", minHeight: 70 }}
          placeholder="Add a note for other staff (not visible to the learner)…"
          value={newNote}
          onChange={(e) => setNewNote(e.target.value)}
        />
        <div className="action-row">
          <button className="btn btn-primary" onClick={submitNote}>Add Note</button>
          {mode === "instructor" && (
            <button className="btn btn-outline" onClick={generateReport}>Generate Report</button>
          )}
        </div>
        {notes && notes.length > 0 && (
          <div style={{ marginTop: 14 }}>
            {notes.map((n) => (
              <div key={n.id} className="feedback-line">
                <strong>{n.author_name || "Staff"}</strong> <span className="tag">{n.author_role}</span>
                <div style={{ marginTop: 2 }}>{n.note}</div>
                <div style={{ fontSize: 11, color: "var(--muted)" }}>{new Date(n.created_at).toLocaleString()}</div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
