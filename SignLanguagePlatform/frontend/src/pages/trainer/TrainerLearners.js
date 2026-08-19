import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { trainerApi } from "../../api/client";

export default function TrainerLearners() {
  const [learners, setLearners] = useState(null);
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    const timeout = setTimeout(() => {
      trainerApi
        .learners(search)
        .then(({ data }) => setLearners(data))
        .catch(() => setError("Could not load learners."));
    }, 250);
    return () => clearTimeout(timeout);
  }, [search]);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-800">My Learners</h1>
          <p className="text-slate-500 text-sm">Click a learner to view their full profile and add guidance.</p>
        </div>
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search by name or email..."
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm w-64"
        />
      </div>

      {error && (
        <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-3 mb-4">
          {error}
        </div>
      )}

      {learners === null ? (
        <p className="text-slate-400 text-sm">Loading...</p>
      ) : learners.length === 0 ? (
        <p className="text-slate-400 text-sm">No learners found.</p>
      ) : (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {learners.map((u) => (
            <Link
              key={u.user_id}
              to={`/trainer/learners/${u.user_id}`}
              className="bg-white border border-slate-200 hover:border-teal-300 rounded-xl p-4 transition"
            >
              <div className="flex items-center justify-between mb-2">
                <p className="font-semibold text-slate-800">{u.full_name}</p>
                {u.accuracy !== null && u.accuracy < 60 && (
                  <span className="text-xs font-bold px-2 py-0.5 rounded-full bg-rose-100 text-rose-700">
                    Needs Attention
                  </span>
                )}
              </div>
              <p className="text-xs text-slate-400 mb-3">{u.email}</p>
              <div className="flex items-center justify-between text-sm">
                <span className="text-slate-500">
                  Accuracy: <strong className="text-slate-700">{u.accuracy !== null ? `${u.accuracy}%` : "-"}</strong>
                </span>
                <span className="text-slate-500">{u.total_practice_attempts} attempts</span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
