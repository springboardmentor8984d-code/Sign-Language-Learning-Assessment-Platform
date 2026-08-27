import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { instructorApi } from "../../api/client";
import { useAuth } from "../../context/AuthContext";

export default function InstructorDashboard() {
  const { user } = useAuth();
  const [overview, setOverview] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    instructorApi
      .overview()
      .then(({ data }) => setOverview(data))
      .catch(() => setError("Could not load your dashboard."));
  }, []);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
      <h1 className="text-2xl font-bold text-slate-800 mb-1">
        Welcome back, {user?.full_name?.split(" ")[0]} 👋
      </h1>
      <p className="text-slate-500 text-sm mb-6">Here's what's happening across your courses.</p>

      {error && (
        <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-3 mb-4">
          {error}
        </div>
      )}

      {!overview ? (
        <p className="text-slate-400">Loading...</p>
      ) : (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
            <Card label="Total Courses" value={overview.total_courses} icon="📚" accent="text-indigo-600" />
            <Card label="Total Learners" value={overview.total_learners} icon="👥" />
            <Card
              label="Active Learners (7d)"
              value={overview.active_learners_last_7_days}
              icon="⚡"
              accent="text-emerald-600"
            />
            <Card
              label="Pending Assessments"
              value={overview.pending_assessments}
              icon="⏳"
              accent="text-amber-600"
            />
          </div>

          <div className="grid lg:grid-cols-2 gap-6 mb-6">
            <div className="bg-white border border-slate-200 rounded-xl p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-semibold text-slate-800">Course Performance Overview</h3>
                <Link to="/instructor/courses" className="text-xs font-semibold text-indigo-600 hover:underline">
                  Manage Courses →
                </Link>
              </div>
              {overview.course_performance.length === 0 ? (
                <p className="text-sm text-slate-400">
                  You haven't created any courses yet.{" "}
                  <Link to="/instructor/courses" className="text-indigo-600 font-semibold">
                    Create your first course
                  </Link>
                  .
                </p>
              ) : (
                <ul className="space-y-2">
                  {overview.course_performance.map((c) => (
                    <li key={c.course_id} className="flex items-center justify-between text-sm">
                      <span className="text-slate-700 font-medium">{c.title}</span>
                      <span className="text-slate-400">
                        {c.lesson_count} lesson(s) ·{" "}
                        <span className={c.status === "published" ? "text-emerald-600" : "text-slate-400"}>
                          {c.status}
                        </span>
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="bg-white border border-slate-200 rounded-xl p-5">
              <h3 className="font-semibold text-slate-800 mb-4">Learner Progress Summary</h3>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <p className="text-xs text-slate-400">Total Practice Attempts</p>
                  <p className="text-2xl font-bold text-slate-800">
                    {overview.learner_progress_summary.total_practice_attempts}
                  </p>
                </div>
                <div>
                  <p className="text-xs text-slate-400">Platform Avg. Accuracy</p>
                  <p className="text-2xl font-bold text-emerald-600">
                    {overview.learner_progress_summary.average_accuracy !== null
                      ? `${overview.learner_progress_summary.average_accuracy}%`
                      : "N/A"}
                  </p>
                </div>
              </div>
            </div>
          </div>

          <div className="bg-white border border-slate-200 rounded-xl p-5">
            <h3 className="font-semibold text-slate-800 mb-4">Recent Learner Activity</h3>
            {overview.recent_learner_activity.length === 0 ? (
              <p className="text-sm text-slate-400">No practice activity yet.</p>
            ) : (
              <div className="divide-y divide-slate-100">
                {overview.recent_learner_activity.map((a, i) => (
                  <div key={i} className="flex items-center justify-between py-2 text-sm">
                    <span className="text-slate-700">
                      <strong>{a.learner_name}</strong> signed <strong>{a.expected_label}</strong>
                    </span>
                    <span className={a.is_correct ? "text-emerald-600" : "text-rose-600"}>
                      {a.is_correct ? "Correct" : `Predicted ${a.predicted_label}`}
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
