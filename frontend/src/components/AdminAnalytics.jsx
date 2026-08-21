import { useEffect, useState } from "react";
import { api } from "../api.js";
import { MetricCard, MetricRow, LoadingState, ErrorState, EmptyState } from "./shared/Widgets.jsx";

export default function AdminAnalytics() {
  const [overview, setOverview] = useState(null);
  const [difficult, setDifficult] = useState(null);
  const [error, setError] = useState(null);

  function load() {
    setError(null);
    api("/admin/analytics/platform").then(setOverview).catch(setError);
    api("/admin/analytics/difficult-signs?min_samples=5").then(setDifficult).catch(() => setDifficult([]));
  }

  useEffect(load, []);

  if (error) return <ErrorState error={error} onRetry={load} />;
  if (!overview) return <LoadingState />;

  return (
    <div>
      <MetricRow>
        <MetricCard label="Total Users" value={overview.total_users} />
        <MetricCard label="Active Learners (30d)" value={overview.active_learners_30d} />
        <MetricCard label="Active Courses" value={overview.active_courses} />
        <MetricCard label="Practice Sessions" value={overview.total_practice_sessions} />
        <MetricCard label="Accepted Assessments" value={overview.total_accepted_assessments} />
        <MetricCard label="Recent Activity (7d)" value={overview.recent_activity_7d} />
      </MetricRow>

      <div className="section-title" style={{ marginTop: 20 }}>Users by Role</div>
      <div className="card">
        {Object.entries(overview.users_by_role).map(([role, count]) => (
          <div key={role} className="list-row"><span>{role.replace(/_/g, " ")}</span><span className="tag">{count}</span></div>
        ))}
      </div>

      <div className="section-title" style={{ marginTop: 20 }}>
        Platform-Wide Average Gesture Quality (system metric, distinct from any individual learner's score)
      </div>
      <div className="card">
        <div className="stat-value">{overview.average_platform_gesture_quality ?? "—"}</div>
      </div>

      <div className="section-title" style={{ marginTop: 20 }}>
        Difficult Signs (minimum 5 attempts across all learners)
      </div>
      {!difficult ? (
        <LoadingState />
      ) : difficult.length === 0 ? (
        <EmptyState message="Not enough platform-wide data yet to identify difficult signs." />
      ) : (
        <div className="card">
          {difficult.map((d) => (
            <div key={d.sign} className="list-row">
              <span>{d.sign} ({d.sample_count} attempts)</span>
              <span className="tag">quality {d.average_gesture_quality} · accuracy {Math.round(d.accuracy_rate * 100)}%</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
