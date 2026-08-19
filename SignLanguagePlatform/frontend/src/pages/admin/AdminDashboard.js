import React, { useEffect, useState } from "react";
import { adminApi } from "../../api/client";

export default function AdminDashboard() {
  const [overview, setOverview] = useState(null);
  const [charts, setCharts] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    adminApi
      .overview()
      .then(({ data }) => setOverview(data))
      .catch(() => setError("Could not load admin overview."));
    adminApi
      .charts()
      .then(({ data }) => setCharts(data))
      .catch(() => {});
  }, []);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
      <h1 className="text-2xl font-bold text-slate-800 mb-1">Admin Dashboard</h1>
      <p className="text-slate-500 text-sm mb-6">Platform-wide overview, computed from real usage data.</p>

      {error && (
        <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-3 mb-4">
          {error}
        </div>
      )}

      {!overview ? (
        <p className="text-slate-400">Loading...</p>
      ) : (
        <>
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4 mb-8">
            <Card label="Total Users" value={overview.total_users} />
            <Card label="Active (7d)" value={overview.active_users_last_7_days} accent="text-emerald-600" />
            <Card label="Total Assessments" value={overview.total_assessments} />
            <Card label="Completed" value={overview.completed_assessments} />
            <Card
              label="Avg. Accuracy"
              value={overview.average_accuracy !== null ? `${overview.average_accuracy}%` : "N/A"}
              accent="text-brand-600"
            />
            <Card label="Certificates Issued" value={overview.total_certificates_issued} accent="text-amber-600" />
          </div>

          {charts && (
            <div className="grid md:grid-cols-2 gap-6">
              <div className="bg-white border border-slate-200 rounded-xl p-5">
                <h3 className="font-semibold text-slate-800 mb-3">Assessment Pass/Fail</h3>
                {charts.assessment_pass_fail.passed + charts.assessment_pass_fail.failed === 0 ? (
                  <p className="text-sm text-slate-400">No completed assessments yet.</p>
                ) : (
                  <div className="space-y-2">
                    <BarRow
                      label="Passed"
                      value={charts.assessment_pass_fail.passed}
                      total={charts.assessment_pass_fail.passed + charts.assessment_pass_fail.failed}
                      color="bg-emerald-500"
                    />
                    <BarRow
                      label="Failed"
                      value={charts.assessment_pass_fail.failed}
                      total={charts.assessment_pass_fail.passed + charts.assessment_pass_fail.failed}
                      color="bg-rose-500"
                    />
                  </div>
                )}
              </div>

              <div className="bg-white border border-slate-200 rounded-xl p-5">
                <h3 className="font-semibold text-slate-800 mb-3">Top Learning Streaks</h3>
                {charts.top_streaks.length === 0 ? (
                  <p className="text-sm text-slate-400">No active streaks yet.</p>
                ) : (
                  <div className="space-y-2">
                    {charts.top_streaks.map((s, i) => (
                      <div key={i} className="flex items-center justify-between text-sm">
                        <span className="text-slate-700">{s.full_name}</span>
                        <span className="font-bold text-amber-600">{s.streak_days} day(s) 🔥</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

function Card({ label, value, accent }) {
  return (
    <div className="bg-white border border-slate-200 rounded-xl p-4">
      <p className="text-xs font-semibold text-slate-400 uppercase tracking-wide">{label}</p>
      <p className={`text-2xl font-black mt-1 ${accent || "text-slate-800"}`}>{value}</p>
    </div>
  );
}

function BarRow({ label, value, total, color }) {
  const pct = total ? Math.round((value / total) * 100) : 0;
  return (
    <div>
      <div className="flex justify-between text-xs text-slate-500 mb-1">
        <span>{label}</span>
        <span>
          {value} ({pct}%)
        </span>
      </div>
      <div className="w-full bg-slate-100 rounded-full h-2">
        <div className={`h-2 rounded-full ${color}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}
