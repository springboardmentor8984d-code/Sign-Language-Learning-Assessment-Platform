import React, { useEffect, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router-dom";
import { assessmentsApi, analyticsApi } from "../api/client";

export default function AssessmentResult() {
  const { attemptId } = useParams();
  const location = useLocation();
  const navigate = useNavigate();

  const [result, setResult] = useState(location.state || null);
  const [recommendations, setRecommendations] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!result) {
      assessmentsApi
        .result(attemptId)
        .then(({ data }) => setResult(data))
        .catch(() => setError("Could not load your result."));
    }
    if (result && !result.passed) {
      analyticsApi
        .recommendations(5)
        .then(({ data }) => setRecommendations(data.recommendations))
        .catch(() => setRecommendations([]));
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [attemptId, result?.passed]);

  if (error) {
    return (
      <div className="max-w-2xl mx-auto px-4 py-10">
        <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-3">
          {error}
        </div>
      </div>
    );
  }
  if (!result) {
    return <div className="max-w-2xl mx-auto px-4 py-10 text-slate-400">Loading result...</div>;
  }

  const accuracy = result.total_questions ? Math.round((result.correct_answers / result.total_questions) * 100) : 0;

  return (
    <div className="max-w-2xl mx-auto px-4 sm:px-6 py-10">
      <div className={`rounded-2xl p-8 text-center border-2 ${result.passed ? "bg-emerald-50 border-emerald-200" : "bg-amber-50 border-amber-200"}`}>
        <p className="text-5xl mb-3">{result.passed ? "🎉" : "💪"}</p>
        <h1 className="text-2xl font-bold text-slate-800 mb-1">
          {result.passed ? "Congratulations! You Passed" : "Keep Practicing"}
        </h1>
        <p className="text-slate-500 text-sm mb-6">Assessment Completed</p>

        <div className="grid grid-cols-2 gap-4 mb-6">
          <Stat label="Score" value={`${result.score?.toFixed(1)}%`} />
          <Stat label="Accuracy" value={`${accuracy}%`} />
          <Stat label="Correct" value={result.correct_answers} accent="text-emerald-600" />
          <Stat label="Incorrect" value={result.incorrect_answers} accent="text-rose-600" />
          {result.average_confidence != null && (
            <Stat label="Avg. Confidence" value={`${(result.average_confidence * 100).toFixed(0)}%`} />
          )}
          {result.average_response_time != null && (
            <Stat label="Avg. Response Time" value={`${result.average_response_time.toFixed(1)}s`} />
          )}
        </div>

        <p className="text-sm text-slate-500 mb-6">
          Passing score required: <strong>{result.passing_score}%</strong>
        </p>

        {result.passed ? (
          <div className="bg-white border border-emerald-200 rounded-xl p-4 mb-4">
            <p className="font-semibold text-emerald-700">🏆 Certificate Earned</p>
            <button
              onClick={() => navigate("/certificates")}
              className="mt-2 text-sm font-semibold text-brand-600 hover:underline"
            >
              View your certificate →
            </button>
          </div>
        ) : null}

        <div className="flex gap-3 justify-center">
          <button
            onClick={() => navigate("/assessments")}
            className="bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold px-5 py-2.5 rounded-lg transition"
          >
            Back to Assessments
          </button>
          <button
            onClick={() => navigate("/practice")}
            className="bg-brand-600 hover:bg-brand-700 text-white font-semibold px-5 py-2.5 rounded-lg transition"
          >
            Go to Practice
          </button>
        </div>
      </div>

      {!result.passed && recommendations && recommendations.length > 0 && (
        <div className="mt-6 bg-white border border-slate-200 rounded-xl p-5">
          <h3 className="font-semibold text-slate-800 mb-3">Recommended Practice</h3>
          <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-3">
            {recommendations.map((r) => (
              <div key={r.label} className="rounded-lg border border-slate-100 p-3 text-center">
                <p className="text-2xl font-black text-brand-600">{r.label}</p>
                <p className="text-[11px] text-amber-600 font-medium mt-0.5">{r.reason}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function Stat({ label, value, accent }) {
  return (
    <div className="bg-white rounded-lg p-3">
      <p className="text-xs text-slate-400">{label}</p>
      <p className={`text-xl font-bold ${accent || "text-slate-800"}`}>{value}</p>
    </div>
  );
}
