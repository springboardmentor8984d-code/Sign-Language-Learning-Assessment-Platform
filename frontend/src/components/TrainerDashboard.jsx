import { useEffect, useState } from "react";
import { api } from "../api.js";
import { MetricCard, MetricRow, EmptyState, LoadingState, ErrorState, Pagination, NeedsAttentionBadge } from "./shared/Widgets.jsx";
import StaffLearnerDetail from "./StaffLearnerDetail.jsx";

export default function TrainerDashboard({ showToast }) {
  const [selectedLearnerId, setSelectedLearnerId] = useState(null);

  if (selectedLearnerId) {
    return (
      <StaffLearnerDetail
        learnerId={selectedLearnerId}
        mode="trainer"
        onBack={() => setSelectedLearnerId(null)}
        showToast={showToast}
      />
    );
  }

  return <TrainerHome onSelectLearner={setSelectedLearnerId} showToast={showToast} />;
}

function TrainerHome({ onSelectLearner, showToast }) {
  const [metrics, setMetrics] = useState(null);
  const [error, setError] = useState(null);
  const [learners, setLearners] = useState(null);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);

  function loadMetrics() {
    setError(null);
    api("/staff/dashboard/trainer-metrics").then(setMetrics).catch(setError);
  }

  function loadLearners(p = page) {
    api(`/staff/learners?page=${p}&page_size=10`)
      .then((res) => {
        setLearners(res.learners);
        setTotal(res.total);
        setPage(res.page);
      })
      .catch((e) => showToast?.(e.message, true));
  }

  useEffect(() => {
    loadMetrics();
    loadLearners(1);
  }, []);

  if (error) return <ErrorState error={error} onRetry={loadMetrics} />;
  if (!metrics || !learners) return <LoadingState />;

  return (
    <div className="view">
      <h1 className="page-title">Accessibility Trainer Dashboard</h1>
      <p className="page-sub">Gesture execution, correction patterns, and stability across your assigned learners.</p>

      <MetricRow>
        <MetricCard label="Assigned Learners" value={metrics.assigned_learners} />
        <MetricCard label="Repeated Gesture Issues" value={metrics.learners_with_repeated_gesture_issues} />
        <MetricCard label="Avg. Gesture Quality" value={metrics.average_gesture_quality ?? "—"} />
        <MetricCard label="Stability Issues" value={metrics.learners_with_stability_issues} />
        <MetricCard label="Recent Training Activity" value={metrics.recent_training_activity} />
      </MetricRow>

      <div className="section-title" style={{ marginTop: 24 }}>Frequent Correction Categories</div>
      {metrics.frequent_correction_categories.length === 0 ? (
        <EmptyState message="No recurring gesture issues detected yet." />
      ) : (
        <div className="card">
          {metrics.frequent_correction_categories.map((c) => (
            <div key={c.category} className="list-row">
              <span>{c.category.replace(/_/g, " ")}</span>
              <span className="tag">{c.count}</span>
            </div>
          ))}
        </div>
      )}

      <div className="section-title" style={{ marginTop: 24 }}>Learners</div>
      {learners.length === 0 ? (
        <EmptyState message="No learners are currently assigned." />
      ) : (
        <>
          {learners.map((l) => (
            <div key={l.id} className="card lesson-card" onClick={() => onSelectLearner(l.id)} style={{ cursor: "pointer" }}>
              <div>
                <strong>{l.name}</strong> <NeedsAttentionBadge needsAttention={l.needs_attention} />
              </div>
              <div style={{ textAlign: "right", fontSize: 13, color: "var(--muted)" }}>
                {l.total_meaningful_attempts} attempts
              </div>
            </div>
          ))}
          <Pagination page={page} pageSize={10} total={total} onPageChange={loadLearners} />
        </>
      )}
    </div>
  );
}
