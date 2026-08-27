import React, { useEffect, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  Cell,
} from "recharts";
import { analyticsApi } from "../api/client";

const COLORS = ["#4f46e5", "#6366f1", "#818cf8", "#a5b4fc", "#c7d2fe"];

export default function AnalyticsDashboard() {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    analyticsApi
      .summary()
      .then(({ data }) => setSummary(data))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="max-w-6xl mx-auto px-4 py-10 text-slate-400">Loading analytics...</div>;
  }

  if (!summary || summary.total_attempts === 0) {
    return (
      <div className="max-w-6xl mx-auto px-4 py-10 text-center text-slate-400">
        No analytics yet — complete a practice session first.
      </div>
    );
  }

  const mistakeData = Object.entries(summary.mistake_distribution).map(([label, count]) => ({
    label,
    count,
  }));

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-800">Analytics</h1>
        <p className="text-slate-500 text-sm">A deeper look at your accuracy and mistake patterns.</p>
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200 rounded-xl p-5">
          <h3 className="font-semibold text-slate-800 mb-4">Weakest Letters</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={summary.weakest_letters}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="label" />
              <YAxis domain={[0, 1]} tickFormatter={(v) => `${(v * 100).toFixed(0)}%`} width={40} />
              <Tooltip formatter={(v) => `${(v * 100).toFixed(0)}%`} />
              <Bar dataKey="accuracy" radius={[4, 4, 0, 0]}>
                {summary.weakest_letters.map((_, i) => (
                  <Cell key={i} fill="#f87171" />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-5">
          <h3 className="font-semibold text-slate-800 mb-4">Strongest Letters</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={summary.strongest_letters}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="label" />
              <YAxis domain={[0, 1]} tickFormatter={(v) => `${(v * 100).toFixed(0)}%`} width={40} />
              <Tooltip formatter={(v) => `${(v * 100).toFixed(0)}%`} />
              <Bar dataKey="accuracy" radius={[4, 4, 0, 0]}>
                {summary.strongest_letters.map((_, i) => (
                  <Cell key={i} fill="#34d399" />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-5">
        <h3 className="font-semibold text-slate-800 mb-4">Mistake Distribution</h3>
        {mistakeData.length === 0 ? (
          <p className="text-sm text-slate-400">No mistakes recorded yet — great job!</p>
        ) : (
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={mistakeData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="label" />
              <YAxis allowDecimals={false} width={30} />
              <Tooltip />
              <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                {mistakeData.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-5">
        <h3 className="font-semibold text-slate-800 mb-3">Most Mistaken Letters</h3>
        {summary.most_mistaken_letters.length === 0 ? (
          <p className="text-sm text-slate-400">No mistakes recorded yet.</p>
        ) : (
          <div className="divide-y divide-slate-100">
            {summary.most_mistaken_letters.map((s) => (
              <div key={s.label} className="flex items-center justify-between py-2 text-sm">
                <span className="font-semibold text-slate-700">{s.label}</span>
                <span className="text-slate-500">
                  {s.correct}/{s.attempts} correct ({(s.accuracy * 100).toFixed(0)}%)
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
