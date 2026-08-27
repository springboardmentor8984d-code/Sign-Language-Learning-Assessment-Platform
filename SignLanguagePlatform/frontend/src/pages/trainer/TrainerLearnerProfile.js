import React, { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { trainerApi } from "../../api/client";

export default function TrainerLearnerProfile() {
  const { learnerId } = useParams();
  const [profile, setProfile] = useState(null);
  const [error, setError] = useState("");
  const [noteText, setNoteText] = useState("");
  const [savingNote, setSavingNote] = useState(false);

  const refresh = () => {
    trainerApi
      .learnerProfile(learnerId)
      .then(({ data }) => setProfile(data))
      .catch(() => setError("Could not load this learner's profile."));
  };

  useEffect(refresh, [learnerId]);

  const handleAddNote = async (e) => {
    e.preventDefault();
    if (!noteText.trim()) return;
    setSavingNote(true);
    try {
      await trainerApi.addNote(learnerId, noteText.trim());
      setNoteText("");
      refresh();
    } finally {
      setSavingNote(false);
    }
  };

  if (error) {
    return (
      <div className="max-w-4xl mx-auto px-4 py-10">
        <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-3">{error}</div>
      </div>
    );
  }
  if (!profile) {
    return <div className="max-w-4xl mx-auto px-4 py-10 text-slate-400">Loading...</div>;
  }

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-8">
      <Link to="/trainer/learners" className="text-sm text-teal-600 font-semibold mb-4 inline-block">
        ← Back to My Learners
      </Link>

      <div className="bg-white border border-slate-200 rounded-xl p-6 mb-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-slate-800">{profile.full_name}</h1>
            <p className="text-slate-500 text-sm">{profile.email}</p>
            <p className="text-xs text-slate-400 mt-1">
              Joined {new Date(profile.joined_at).toLocaleDateString()}
            </p>
          </div>
          <div className="text-right">
            <p className="text-xs text-slate-400">Overall Accuracy</p>
            <p className="text-3xl font-black text-teal-600">
              {profile.overall_accuracy !== null ? `${profile.overall_accuracy}%` : "N/A"}
            </p>
            <p className="text-xs text-slate-400">{profile.total_practice_attempts} attempts</p>
          </div>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6 mb-6">
        {/* Weak signs */}
        <div className="bg-white border border-slate-200 rounded-xl p-5">
          <h3 className="font-semibold text-slate-800 mb-3">Weak Signs</h3>
          {profile.weak_signs.length === 0 ? (
            <p className="text-sm text-slate-400">Not enough data yet.</p>
          ) : (
            <ul className="space-y-2">
              {profile.weak_signs.map((w) => (
                <li key={w.label} className="flex justify-between text-sm">
                  <span className="font-semibold text-slate-700">Letter {w.label}</span>
                  <span className="text-slate-400">{w.accuracy}% ({w.attempts} attempts)</span>
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Recommendations */}
        <div className="bg-white border border-slate-200 rounded-xl p-5">
          <h3 className="font-semibold text-slate-800 mb-3">Recommended Practice</h3>
          {profile.recommendations.length === 0 ? (
            <p className="text-sm text-slate-400">No recommendations yet.</p>
          ) : (
            <div className="flex flex-wrap gap-2">
              {profile.recommendations.map((r) => (
                <span
                  key={r.label}
                  className="px-3 py-1.5 rounded-lg bg-teal-50 text-teal-700 text-sm font-semibold"
                  title={r.reason}
                >
                  {r.label} · {r.reason}
                </span>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Assessment history */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 mb-6">
        <h3 className="font-semibold text-slate-800 mb-3">Assessment History</h3>
        {profile.assessment_history.length === 0 ? (
          <p className="text-sm text-slate-400">No completed assessments yet.</p>
        ) : (
          <ul className="divide-y divide-slate-100">
            {profile.assessment_history.map((a, i) => (
              <li key={i} className="flex justify-between py-2 text-sm">
                <span className="text-slate-700">{a.assessment_title}</span>
                <span className={a.passed ? "text-emerald-600 font-semibold" : "text-rose-600 font-semibold"}>
                  {a.score?.toFixed(1)}% {a.passed ? "PASS" : "FAIL"}
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Recent practice */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 mb-6">
        <h3 className="font-semibold text-slate-800 mb-3">Recent Practice (Gesture-Recognition Results)</h3>
        {profile.recent_practice.length === 0 ? (
          <p className="text-sm text-slate-400">No practice attempts yet.</p>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {profile.recent_practice.slice(0, 12).map((p, i) => (
              <div
                key={i}
                className={`text-xs rounded-lg p-2 border ${
                  p.is_correct ? "bg-emerald-50 border-emerald-100" : "bg-rose-50 border-rose-100"
                }`}
              >
                <p className="font-bold">{p.expected_label}</p>
                <p className="text-slate-500">
                  {p.is_correct ? "Correct" : `→ ${p.predicted_label}`}
                  {p.confidence != null && ` (${Math.round(p.confidence * 100)}%)`}
                </p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Guidance / notes */}
      <div className="bg-white border border-slate-200 rounded-xl p-5">
        <h3 className="font-semibold text-slate-800 mb-3">Guidance &amp; Feedback</h3>
        <form onSubmit={handleAddNote} className="flex gap-2 mb-4">
          <input
            value={noteText}
            onChange={(e) => setNoteText(e.target.value)}
            placeholder="Add a note for this learner..."
            className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <button
            type="submit"
            disabled={savingNote || !noteText.trim()}
            className="bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white font-semibold px-4 py-2 rounded-lg transition text-sm"
          >
            Add Note
          </button>
        </form>
        {profile.notes.length === 0 ? (
          <p className="text-sm text-slate-400">No guidance notes yet.</p>
        ) : (
          <ul className="space-y-3">
            {profile.notes.map((n) => (
              <li key={n.id} className="border-l-2 border-teal-200 pl-3">
                <p className="text-sm text-slate-700">{n.message}</p>
                <p className="text-xs text-slate-400 mt-0.5">
                  {n.author_name} · {new Date(n.created_at).toLocaleString()}
                </p>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
