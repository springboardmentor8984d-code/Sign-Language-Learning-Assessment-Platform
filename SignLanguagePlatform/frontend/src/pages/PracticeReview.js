import React, { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";
import { analyticsApi } from "../api/client";

/**
 * Practice Review screen (mentor requirement #21).
 *
 * Shown after a practice session ends. Everything here comes from
 * `GET /api/v1/analytics/practice-review`, which derives every number
 * from real `attempts` rows -- nothing is hardcoded or simulated.
 */
export default function PracticeReview() {
  const [searchParams] = useSearchParams();
  const sessionId = searchParams.get("session");
  const navigate = useNavigate();

  const [review, setReview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    setLoading(true);
    analyticsApi
      .practiceReview(sessionId)
      .then(({ data }) => setReview(data))
      .catch(() => setError("Could not load your practice review."))
      .finally(() => setLoading(false));
  }, [sessionId]);

  if (loading) {
    return <div className="max-w-5xl mx-auto px-4 sm:px-6 py-10 text-slate-500">Loading practice review...</div>;
  }

  if (error || !review) {
    return (
      <div className="max-w-5xl mx-auto px-4 sm:px-6 py-10">
        <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-3">
          {error || "No review data available yet -- complete a few practice attempts first."}
        </div>
      </div>
    );
  }

  const accuracyPct = review.total_attempts
    ? Math.round((review.correct_attempts / review.total_attempts) * 100)
    : 0;

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-800">Practice Review</h1>
        <button
          onClick={() => navigate("/practice")}
          className="text-sm font-medium text-brand-600 hover:text-brand-700"
        >
          ← Back to Practice
        </button>
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <SummaryCard label="Overall Score" value={`${review.overall_score.toFixed(1)}`} accent="brand" />
        <SummaryCard label="Accuracy" value={`${accuracyPct}%`} accent="emerald" />
        <SummaryCard label="Correct" value={review.correct_attempts} accent="emerald" />
        <SummaryCard label="Incorrect" value={review.incorrect_attempts} accent="rose" />
      </div>

      {/* Confidence trend */}
      <div className="bg-white border border-slate-200 rounded-xl p-5">
        <h2 className="text-sm font-semibold text-slate-500 uppercase tracking-wide mb-4">
          Confidence Trend Across Attempts
        </h2>
        {review.confidence_trend.length > 0 ? (
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={review.confidence_trend}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="attempt_number" tick={{ fontSize: 12 }} />
              <YAxis domain={[0, 1]} tick={{ fontSize: 12 }} />
              <Tooltip formatter={(v) => `${(v * 100).toFixed(0)}%`} />
              <Line type="monotone" dataKey="confidence" stroke="#6366f1" strokeWidth={2} dot={{ r: 3 }} />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <p className="text-sm text-slate-400">No attempts yet.</p>
        )}
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        {/* Weakest gestures + recommendations */}
        <div className="bg-white border border-slate-200 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-slate-500 uppercase tracking-wide mb-4">
            Weakest Gestures
          </h2>
          {review.weakest_gestures.length === 0 ? (
            <p className="text-sm text-slate-400">Not enough data yet.</p>
          ) : (
            <ul className="space-y-2">
              {review.weakest_gestures.map((g) => (
                <li key={g.label} className="flex items-center justify-between text-sm">
                  <span className="font-semibold text-slate-700">Letter {g.label}</span>
                  <span className="text-slate-500">
                    {g.accuracy.toFixed(0)}% accuracy ({g.correct}/{g.attempts})
                  </span>
                </li>
              ))}
            </ul>
          )}

          {review.recommended_next_gestures.length > 0 && (
            <div className="mt-4 pt-4 border-t border-slate-100">
              <p className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-2">
                Recommended Next
              </p>
              <div className="flex flex-wrap gap-2">
                {review.recommended_next_gestures.map((label) => (
                  <button
                    key={label}
                    onClick={() => navigate(`/practice?letter=${label}`)}
                    className="px-3 py-1.5 rounded-lg bg-brand-50 text-brand-700 text-sm font-semibold hover:bg-brand-100"
                  >
                    Practice {label}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Common mistakes */}
        <div className="bg-white border border-slate-200 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-slate-500 uppercase tracking-wide mb-4">
            Most Common Mistakes
          </h2>
          {review.most_common_mistakes.length === 0 ? (
            <p className="text-sm text-slate-400">No mistakes recorded -- nice work!</p>
          ) : (
            <ul className="space-y-2">
              {review.most_common_mistakes.map((m, i) => (
                <li key={i} className="flex items-center justify-between text-sm">
                  <span className="font-mono text-slate-700">{m.mistake}</span>
                  <span className="text-slate-500">{m.count}x</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>

      {/* Gesture-specific feedback */}
      {Object.keys(review.gesture_specific_feedback || {}).length > 0 && (
        <div className="bg-white border border-slate-200 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-slate-500 uppercase tracking-wide mb-4">
            Gesture-Specific Feedback
          </h2>
          <div className="space-y-3">
            {Object.entries(review.gesture_specific_feedback).map(([label, messages]) => (
              <div key={label}>
                <p className="text-sm font-semibold text-slate-700">Letter {label}</p>
                <ul className="text-sm text-slate-500 list-disc list-inside">
                  {messages.map((msg, i) => (
                    <li key={i}>{msg}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function SummaryCard({ label, value, accent }) {
  const accentClasses = {
    brand: "text-brand-600",
    emerald: "text-emerald-600",
    rose: "text-rose-600",
  };
  return (
    <div className="bg-white border border-slate-200 rounded-xl p-4 text-center">
      <p className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-1">{label}</p>
      <p className={`text-2xl font-bold ${accentClasses[accent] || "text-slate-700"}`}>{value}</p>
    </div>
  );
}
