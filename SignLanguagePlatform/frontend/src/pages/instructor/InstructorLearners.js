import React, { useEffect, useState } from "react";
import { instructorApi } from "../../api/client";

export default function InstructorLearners() {
  const [learners, setLearners] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    instructorApi
      .learners()
      .then(({ data }) => setLearners(data))
      .catch(() => setError("Could not load learner performance."));
  }, []);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
      <h1 className="text-2xl font-bold text-slate-800 mb-1">Learners</h1>
      <p className="text-slate-500 text-sm mb-6">
        View learner accuracy, streaks, and progress across the platform.
      </p>

      {error && (
        <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-3 mb-4">
          {error}
        </div>
      )}

      <div className="bg-white border border-slate-200 rounded-xl overflow-x-auto">
        {learners === null ? (
          <p className="p-6 text-slate-400 text-sm">Loading...</p>
        ) : learners.length === 0 ? (
          <p className="p-6 text-slate-400 text-sm">No learners found.</p>
        ) : (
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-slate-500 text-xs uppercase">
              <tr>
                <th className="text-left px-4 py-3">Name</th>
                <th className="text-left px-4 py-3">Email</th>
                <th className="text-right px-4 py-3">Accuracy</th>
                <th className="text-right px-4 py-3">Streak</th>
                <th className="text-right px-4 py-3">Practice Attempts</th>
                <th className="text-right px-4 py-3">Assessments</th>
                <th className="text-right px-4 py-3">Certificates</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {learners.map((u) => (
                <tr key={u.user_id}>
                  <td className="px-4 py-3 font-medium text-slate-800">{u.full_name}</td>
                  <td className="px-4 py-3 text-slate-500">{u.email}</td>
                  <td className="px-4 py-3 text-right">{u.accuracy !== null ? `${u.accuracy}%` : "-"}</td>
                  <td className="px-4 py-3 text-right">{u.streak_days > 0 ? `${u.streak_days}🔥` : "-"}</td>
                  <td className="px-4 py-3 text-right">{u.total_practice_attempts}</td>
                  <td className="px-4 py-3 text-right">{u.assessment_attempts}</td>
                  <td className="px-4 py-3 text-right font-semibold text-amber-600">{u.certificates_earned}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
