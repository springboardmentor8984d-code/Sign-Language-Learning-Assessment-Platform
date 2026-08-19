import React, { useEffect, useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { adminApi } from "../../api/client";

export default function AdminAnalytics() {
  const [charts, setCharts] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    adminApi
      .charts()
      .then(({ data }) => setCharts(data))
      .catch(() => setError("Could not load analytics."));
  }, []);

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
      <h1 className="text-2xl font-bold text-slate-800 mb-1">Platform Analytics</h1>
      <p className="text-slate-500 text-sm mb-6">Real, database-derived charts -- no simulated statistics.</p>

      {error && (
        <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-3 mb-4">
          {error}
        </div>
      )}

      {!charts ? (
        <p className="text-slate-400">Loading...</p>
      ) : (
        <div className="space-y-6">
          <div className="bg-white border border-slate-200 rounded-xl p-5">
            <h3 className="font-semibold text-slate-800 mb-4">Certificates Issued Over Time</h3>
            {charts.certificates_over_time.length === 0 ? (
              <p className="text-sm text-slate-400">No certificates issued yet.</p>
            ) : (
              <ResponsiveContainer width="100%" height={240}>
                <BarChart data={charts.certificates_over_time}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#4f46e5" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </div>

          <div className="grid md:grid-cols-2 gap-6">
            <div className="bg-white border border-slate-200 rounded-xl p-5">
              <h3 className="font-semibold text-slate-800 mb-4">Assessment Pass / Fail Distribution</h3>
              <ResponsiveContainer width="100%" height={200}>
                <BarChart
                  data={[
                    { label: "Passed", count: charts.assessment_pass_fail.passed },
                    { label: "Failed", count: charts.assessment_pass_fail.failed },
                  ]}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="label" />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#059669" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>

            <div className="bg-white border border-slate-200 rounded-xl p-5">
              <h3 className="font-semibold text-slate-800 mb-4">Top Learning Streaks</h3>
              {charts.top_streaks.length === 0 ? (
                <p className="text-sm text-slate-400">No active streaks yet.</p>
              ) : (
                <ul className="space-y-2">
                  {charts.top_streaks.map((s, i) => (
                    <li key={i} className="flex justify-between text-sm">
                      <span className="text-slate-700">{s.full_name}</span>
                      <span className="font-bold text-amber-600">{s.streak_days} days</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
