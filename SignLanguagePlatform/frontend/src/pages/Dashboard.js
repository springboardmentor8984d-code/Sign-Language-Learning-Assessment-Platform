import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid } from "recharts";
import { analyticsApi } from "../api/client";

function RecommendedForYou({ recommendations }) {
  if (recommendations === null) {
    return null; // still loading -- don't flash an empty state
  }

  const practiced = recommendations.filter((r) => r.attempts > 0);

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-5 mb-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-semibold text-slate-800">Recommended for You</h3>
        <span className="text-xs text-slate-400">Based on your own practice history</span>
      </div>

      {recommendations.length === 0 || practiced.length === 0 ? (
        <p className="text-sm text-slate-400">
          Keep practicing to unlock personalized recommendations.
        </p>
      ) : (
        <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-3">
          {recommendations.map((r) => (
            <Link
              key={r.label}
              to={`/practice?letter=${r.label}`}
              className="rounded-lg border border-slate-100 hover:border-brand-300 hover:bg-brand-50/50 transition p-3 text-center"
            >
              <p className="text-2xl font-black text-brand-600">{r.label}</p>
              <p className="text-xs text-slate-500 mt-1">
                {r.accuracy !== null ? `${r.accuracy}% accuracy` : "Not practiced"}
              </p>
              <p className="text-[11px] text-amber-600 font-medium mt-0.5">{r.reason}</p>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}

function StatCard({ label, value, sub, accent }) {
  return (
    <div className="bg-white border border-slate-200 rounded-xl p-5">
      <p className="text-xs font-semibold text-slate-400 uppercase tracking-wide">{label}</p>
      <p className={`text-3xl font-black mt-1 ${accent || "text-slate-800"}`}>{value}</p>
      {sub && <p className="text-xs text-slate-400 mt-1">{sub}</p>}
    </div>
  );
}

export default function Dashboard() {
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [recommendations, setRecommendations] = useState(null);

  useEffect(() => {
    let mounted = true;
    analyticsApi
      .summary()
      .then(({ data }) => mounted && setSummary(data))
      .catch(() => mounted && setError("Could not load your analytics yet. Try a practice session first!"))
      .finally(() => mounted && setLoading(false));
    analyticsApi
      .recommendations(5)
      .then(({ data }) => mounted && setRecommendations(data.recommendations))
      .catch(() => mounted && setRecommendations([]));
    return () => {
      mounted = false;
    };
  }, []);

  if (loading) {
    return <div className="max-w-6xl mx-auto px-4 py-10 text-slate-400">Loading dashboard...</div>;
  }

  const hasData = summary && summary.total_attempts > 0;

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">Dashboard</h1>
          <p className="text-slate-500 text-sm">Your ASL learning progress at a glance.</p>
        </div>
        <Link
          to="/practice"
          className="bg-brand-600 hover:bg-brand-700 text-white font-semibold px-5 py-2.5 rounded-lg transition"
        >
          Start Practice
        </Link>
      </div>

      {error && (
        <div className="mb-6 text-sm text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-4 py-3">
          {error}
        </div>
      )}

      {!hasData ? (
        <div className="bg-white border border-slate-200 rounded-xl p-10 text-center">
          <p className="text-4xl mb-3">🤟</p>
          <p className="text-slate-600 font-medium">No practice sessions yet.</p>
          <p className="text-slate-400 text-sm mt-1">
            Head to the Course page and start practicing your first letter!
          </p>
          <Link
            to="/course"
            className="inline-block mt-4 bg-brand-600 hover:bg-brand-700 text-white font-semibold px-5 py-2.5 rounded-lg transition"
          >
            Browse the Course
          </Link>
        </div>
      ) : (
        <>
          <RecommendedForYou recommendations={recommendations} />

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
            <StatCard
              label="Today's Accuracy"
              value={`${(summary.todays_accuracy * 100).toFixed(0)}%`}
              accent="text-brand-600"
            />
            <StatCard label="Practice Sessions" value={summary.practice_sessions} />
            <StatCard label="Total Attempts" value={summary.total_attempts} />
            <StatCard
              label="Average Confidence"
              value={`${(summary.average_confidence * 100).toFixed(0)}%`}
            />
            <StatCard
              label="Weakest Letter"
              value={summary.weakest_letters?.[0]?.label || "-"}
              sub={
                summary.weakest_letters?.[0]
                  ? `${(summary.weakest_letters[0].accuracy * 100).toFixed(0)}% accuracy`
                  : ""
              }
              accent="text-rose-500"
            />
            <StatCard
              label="Strongest Letter"
              value={summary.strongest_letters?.[0]?.label || "-"}
              sub={
                summary.strongest_letters?.[0]
                  ? `${(summary.strongest_letters[0].accuracy * 100).toFixed(0)}% accuracy`
                  : ""
              }
              accent="text-emerald-600"
            />
            <StatCard label="Daily Streak" value={`${summary.daily_streak} day(s)`} accent="text-amber-500" />
            <StatCard
              label="Overall Accuracy"
              value={`${(summary.overall_accuracy * 100).toFixed(0)}%`}
            />
          </div>

          <div className="grid md:grid-cols-2 gap-6 mb-6">
            <div className="bg-white border border-slate-200 rounded-xl p-5">
              <h3 className="font-semibold text-slate-800 mb-4">Accuracy Trend (14 days)</h3>
              <ResponsiveContainer width="100%" height={220}>
                <LineChart data={summary.accuracy_trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 10 }} tickFormatter={(d) => d.slice(5)} />
                  <YAxis domain={[0, 1]} tickFormatter={(v) => `${(v * 100).toFixed(0)}%`} width={40} />
                  <Tooltip formatter={(v) => `${(v * 100).toFixed(0)}%`} />
                  <Line type="monotone" dataKey="accuracy" stroke="#4f46e5" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>

            <div className="bg-white border border-slate-200 rounded-xl p-5">
              <h3 className="font-semibold text-slate-800 mb-4">Confidence Trend (14 days)</h3>
              <ResponsiveContainer width="100%" height={220}>
                <LineChart data={summary.accuracy_trend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 10 }} tickFormatter={(d) => d.slice(5)} />
                  <YAxis domain={[0, 1]} tickFormatter={(v) => `${(v * 100).toFixed(0)}%`} width={40} />
                  <Tooltip formatter={(v) => `${(v * 100).toFixed(0)}%`} />
                  <Line
                    type="monotone"
                    dataKey="average_confidence"
                    stroke="#f472b6"
                    strokeWidth={2}
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="bg-white border border-slate-200 rounded-xl p-5">
            <h3 className="font-semibold text-slate-800 mb-3">Recent Activity</h3>
            <div className="divide-y divide-slate-100">
              {summary.recent_attempts.map((a, i) => (
                <div key={i} className="flex items-center justify-between py-2 text-sm">
                  <div className="flex items-center gap-3">
                    <span
                      className={`w-7 h-7 rounded-full flex items-center justify-center font-bold text-xs ${
                        a.is_correct ? "bg-emerald-100 text-emerald-700" : "bg-rose-100 text-rose-700"
                      }`}
                    >
                      {a.expected_label}
                    </span>
                    <span className="text-slate-500">
                      predicted <span className="font-semibold text-slate-700">{a.predicted_label}</span>
                    </span>
                  </div>
                  <div className="text-slate-400 text-xs">
                    {(a.confidence * 100).toFixed(0)}% · {new Date(a.created_at).toLocaleTimeString()}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
