import { useEffect, useState } from "react";
import { api } from "../api.js";
import { MetricCard, MetricRow, EmptyState, LoadingState, ErrorState, Pagination, NeedsAttentionBadge } from "./shared/Widgets.jsx";
import StaffLearnerDetail from "./StaffLearnerDetail.jsx";

export default function InstructorDashboard({ showToast }) {
  const [selectedLearnerId, setSelectedLearnerId] = useState(null);

  if (selectedLearnerId) {
    return (
      <StaffLearnerDetail
        learnerId={selectedLearnerId}
        mode="instructor"
        onBack={() => setSelectedLearnerId(null)}
        showToast={showToast}
      />
    );
  }

  return <InstructorHome onSelectLearner={setSelectedLearnerId} showToast={showToast} />;
}

function InstructorHome({ onSelectLearner, showToast }) {
  const [dashboard, setDashboard] = useState(null);
  const [error, setError] = useState(null);
  const [learners, setLearners] = useState(null);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);

  function loadDashboard() {
    setError(null);
    api("/staff/dashboard").then(setDashboard).catch(setError);
  }

  function loadLearners(p = page, q = search) {
    const params = new URLSearchParams({ page: p, page_size: 10 });
    if (q) params.set("search", q);
    api(`/staff/learners?${params}`)
      .then((res) => {
        setLearners(res.learners);
        setTotal(res.total);
        setPage(res.page);
      })
      .catch((e) => showToast?.(e.message, true));
  }

  useEffect(() => {
    loadDashboard();
    loadLearners(1, "");
  }, []);

  if (error) return <ErrorState error={error} onRetry={loadDashboard} />;
  if (!dashboard || !learners) return <LoadingState />;

  return (
    <div className="view">
      <h1 className="page-title">Instructor Dashboard</h1>
      <p className="page-sub">Your assigned learners' course progress and performance.</p>

      <MetricRow>
        <MetricCard label="Assigned Learners" value={dashboard.assigned_learners} />
        <MetricCard label="Active Learners" value={dashboard.active_learners} />
        <MetricCard label="Avg. Performance Score" value={dashboard.average_performance_score ?? "—"} />
        <MetricCard label="Avg. Lesson Completion" value={dashboard.average_lesson_completion ?? "—"} />
        <MetricCard label="Needs Attention" value={dashboard.learners_needing_attention} />
      </MetricRow>

      <div className="section-title" style={{ marginTop: 24 }}>Learners</div>
      <input
        className="text-input"
        placeholder="Search by name…"
        value={search}
        onChange={(e) => setSearch(e.target.value)}
        onKeyDown={(e) => e.key === "Enter" && loadLearners(1, search)}
        style={{ marginBottom: 12, maxWidth: 280 }}
      />

      {learners.length === 0 ? (
        <EmptyState message="No learners are currently assigned." />
      ) : (
        <>
          {learners.map((l) => (
            <div key={l.id} className="card lesson-card" onClick={() => onSelectLearner(l.id)} style={{ cursor: "pointer" }}>
              <div>
                <strong>{l.name}</strong>{" "}
                <NeedsAttentionBadge needsAttention={l.needs_attention} />
                <div className="lesson-desc">
                  {l.learning_level || "Level not set"} · Trend: {l.trend?.toLowerCase() || "n/a"}
                </div>
              </div>
              <div style={{ textAlign: "right", fontSize: 13 }}>
                <div>Performance: <strong className="mono">{l.performance_score ?? "—"}</strong></div>
                <div className="mono" style={{ color: "var(--muted)" }}>{l.total_meaningful_attempts} attempts</div>
              </div>
            </div>
          ))}
          <Pagination page={page} pageSize={10} total={total} onPageChange={(p) => loadLearners(p, search)} />
        </>
      )}
    </div>
  );
}
