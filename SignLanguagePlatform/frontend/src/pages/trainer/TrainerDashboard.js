import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { trainerApi } from "../../api/client";
import { useAuth } from "../../context/AuthContext";

export default function TrainerDashboard() {
  const { user } = useAuth();
  const [overview, setOverview] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    trainerApi
      .overview()
      .then(({ data }) => setOverview(data))
      .catch(() => setError("Could not load your dashboard."));
  }, []);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
      <h1 className="text-2xl font-bold text-slate-800 mb-1">
        Welcome back, {user?.full_name?.split(" ")[0]} 👋
      </h1>
      <p className="text-slate-500 text-sm mb-6">Learner engagement and skill development overview.</p>

      {error && (
        <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-3 mb-4">
          {error}
        </div>
      )}

      {!overview ? (
        <p className="text-slate-400">Loading...</p>
      ) : (
        <>
          <div className="grid grid-cols-2 md:grid-cols-5 gap-4 mb-8">
            <Card label="Assigned Learners" value={overview.total_assigned_learners} icon="👥" />
            <Card label="Active (7d)" value={overview.active_learners_last_7_days} icon="⚡" accent="text-emerald-600" />
            <Card
              label="Needing Attention"
              value={overview.learners_needing_attention}
              icon="⚠️"
              accent="text-rose-600"
            />
            <Card
              label="Avg. Skill Progress"
              value={overview.average_skill_progress !== null ? `${overview.average_skill_progress}%` : "N/A"}
              icon="📈"
              accent="text-teal-600"
            />
            <Card label="Practice Today" value={overview.practice_activity_today} icon="🖐️" />
          </div>

          <div className="grid lg:grid-cols-2 gap-6 mb-6">
            <div className="bg-white border border-slate-200 rounded-xl p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold text-slate-800">Weak Skill Areas (Platform-Wide)</h3>
                <Link to="/trainer/learners" className="text-xs font-semibold text-teal-600 hover:underline">
                  View Learners →
                </Link>
              </div>
              {overview.weak_skill_areas.length === 0 ? (
                <p className="text-sm text-slate-400">Not enough practice data yet.</p>
              ) : (
                <ul className="space-y-2">
                  {overview.weak_skill_areas.map((w) => (
                    <li key={w.label} className="flex items-center justify-between text-sm">
                      <span className="font-semibold text-slate-700">Letter {w.label}</span>
                      <span className="text-slate-400">{w.accuracy}% accuracy ({w.attempts} attempts)</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="bg-white border border-slate-200 rounded-xl p-5">
              <h3 className="font-semibold text-slate-800 mb-4">Learner Improvement Trends</h3>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <p className="text-xs font-semibold text-emerald-600 uppercase mb-2">Improving</p>
                  {overview.improvement_trends.improving.length === 0 ? (
                    <p className="text-xs text-slate-400">No data yet.</p>
                  ) : (
                    <ul className="space-y-1.5">
                      {overview.improvement_trends.improving.map((t) => (
                        <li key={t.learner_id} className="text-xs text-slate-600 flex justify-between">
                          <span>{t.learner_name}</span>
                          <span className="text-emerald-600 font-semibold">+{t.change}%</span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
                <div>
                  <p className="text-xs font-semibold text-rose-600 uppercase mb-2">Declining</p>
                  {overview.improvement_trends.declining.length === 0 ? (
                    <p className="text-xs text-slate-400">No data yet.</p>
                  ) : (
                    <ul className="space-y-1.5">
                      {overview.improvement_trends.declining.map((t) => (
                        <li key={t.learner_id} className="text-xs text-slate-600 flex justify-between">
                          <span>{t.learner_name}</span>
                          <span className="text-rose-600 font-semibold">{t.change}%</span>
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              </div>
            </div>
          </div>

          <div className="bg-white border border-slate-200 rounded-xl p-5">
            <h3 className="font-semibold text-slate-800 mb-4">Recent Assessment Results</h3>
            {overview.recent_assessment_results.length === 0 ? (
              <p className="text-sm text-slate-400">No completed assessments yet.</p>
            ) : (
              <div className="divide-y divide-slate-100">
                {overview.recent_assessment_results.map((r, i) => (
                  <div key={i} className="flex items-center justify-between py-2 text-sm">
                    <span className="text-slate-700">
                      <strong>{r.learner_name}</strong> · {r.assessment_title}
                    </span>
                    <span className={r.passed ? "text-emerald-600 font-semibold" : "text-rose-600 font-semibold"}>
                      {r.score?.toFixed(1)}% {r.passed ? "PASS" : "FAIL"}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}

function Card({ label, value, icon, accent }) {
  return (
    <div className="bg-white border border-slate-200 rounded-xl p-4">
      <div className="flex items-center justify-between mb-1">
        <p className="text-xs font-semibold text-slate-400 uppercase tracking-wide">{label}</p>
        <span>{icon}</span>
      </div>
      <p className={`text-2xl font-black ${accent || "text-slate-800"}`}>{value}</p>
    </div>
  );
}
