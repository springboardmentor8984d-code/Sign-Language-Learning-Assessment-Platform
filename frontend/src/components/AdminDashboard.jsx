import { useEffect, useState } from "react";
import { api } from "../api.js";
import { MetricCard, MetricRow, LoadingState, ErrorState } from "./shared/Widgets.jsx";
import AdminUsers from "./AdminUsers.jsx";
import AdminCourses from "./AdminCourses.jsx";
import AdminAssignments from "./AdminAssignments.jsx";
import AdminAssessments from "./AdminAssessments.jsx";
import AdminAnalytics from "./AdminAnalytics.jsx";
import AdminSystem from "./AdminSystem.jsx";
import AdminAuditLog from "./AdminAuditLog.jsx";

const TABS = [
  { key: "overview", label: "Overview" },
  { key: "users", label: "Users" },
  { key: "courses", label: "Courses" },
  { key: "assignments", label: "Assignments" },
  { key: "assessments", label: "Assessments" },
  { key: "analytics", label: "Analytics" },
  { key: "system", label: "System" },
  { key: "audit", label: "Audit Log" },
];

export default function AdminDashboard({ showToast }) {
  const [tab, setTab] = useState("overview");

  return (
    <div className="view">
      <h1 className="page-title">Administrator Dashboard</h1>
      <p className="page-sub">Platform-wide user, course, assignment, and system management.</p>

      <div className="action-row" style={{ marginBottom: 20, borderBottom: "1px solid var(--line)", paddingBottom: 10 }}>
        {TABS.map((t) => (
          <button
            key={t.key}
            className={"btn " + (tab === t.key ? "btn-primary" : "btn-outline")}
            onClick={() => setTab(t.key)}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "overview" && <AdminOverview />}
      {tab === "users" && <AdminUsers showToast={showToast} />}
      {tab === "courses" && <AdminCourses showToast={showToast} />}
      {tab === "assignments" && <AdminAssignments showToast={showToast} />}
      {tab === "assessments" && <AdminAssessments showToast={showToast} />}
      {tab === "analytics" && <AdminAnalytics />}
      {tab === "system" && <AdminSystem />}
      {tab === "audit" && <AdminAuditLog />}
    </div>
  );
}

function AdminOverview() {
  const [overview, setOverview] = useState(null);
  const [error, setError] = useState(null);

  function load() {
    setError(null);
    api("/admin/analytics/platform").then(setOverview).catch(setError);
  }

  useEffect(load, []);

  if (error) return <ErrorState error={error} onRetry={load} />;
  if (!overview) return <LoadingState />;

  return (
    <MetricRow>
      <MetricCard label="Total Users" value={overview.total_users} />
      <MetricCard label="Learners" value={overview.users_by_role.learner} />
      <MetricCard label="Instructors" value={overview.users_by_role.instructor} />
      <MetricCard label="Accessibility Trainers" value={overview.users_by_role.accessibility_trainer} />
      <MetricCard label="Administrators" value={overview.users_by_role.administrator} />
      <MetricCard label="Active Courses" value={overview.active_courses} />
      <MetricCard label="Practice Sessions" value={overview.total_practice_sessions} />
      <MetricCard label="Accepted Assessments" value={overview.total_accepted_assessments} />
    </MetricRow>
  );
}
