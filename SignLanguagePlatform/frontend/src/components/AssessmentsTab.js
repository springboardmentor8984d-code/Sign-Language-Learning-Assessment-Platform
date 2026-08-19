import React, { useState } from "react";
import axios from "axios";

const API_BASE = process.env.REACT_APP_API_BASE_URL || "http://localhost:8000";

const QUIZ_LETTERS = ["A", "B", "C", "D", "E"];

/**
 * Generates a synthetic-but-well-formed 21-landmark hand pose so this
 * tab can exercise the real POST /api/v1/predict contract without
 * requiring the webcam to be open. In the Live Camera tab, these
 * landmarks come from actual MediaPipe detections instead.
 */
function generateSyntheticLandmarks() {
  const landmarks = [];
  for (let i = 0; i < 21; i++) {
    landmarks.push({
      x: 0.4 + Math.random() * 0.2,
      y: 0.3 + (i / 21) * 0.5 + Math.random() * 0.05,
      z: (Math.random() - 0.5) * 0.05,
    });
  }
  return landmarks;
}

export default function AssessmentsTab() {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [score, setScore] = useState(0);
  const [attempted, setAttempted] = useState(0);

  const currentLetter = QUIZ_LETTERS[currentIndex % QUIZ_LETTERS.length];

  const submitAttempt = async () => {
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const landmarks = generateSyntheticLandmarks();
      const response = await axios.post(`${API_BASE}/api/v1/predict`, {
        landmarks,
        hand_label: "Right",
      });
      setResult(response.data);
      setAttempted((n) => n + 1);
      if (response.data.top_label === currentLetter) {
        setScore((s) => s + 1);
      }
    } catch (err) {
      setError(
        err?.response?.data?.detail ||
          "Could not reach the backend. Make sure FastAPI is running on " + API_BASE
      );
    } finally {
      setLoading(false);
    }
  };

  const nextQuestion = () => {
    setCurrentIndex((i) => i + 1);
    setResult(null);
  };

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 py-8">
      <h2 className="text-2xl font-bold text-slate-800 mb-1">Assessments</h2>
      <p className="text-slate-500 mb-6">
        Live-scored quiz that calls the FastAPI{" "}
        <code className="bg-slate-100 px-1 rounded text-brand-700">/api/v1/predict</code> endpoint.
      </p>

      <div className="bg-white rounded-xl border border-slate-200 p-8 text-center">
        <p className="text-sm text-slate-400 mb-2">
          Question {currentIndex + 1} · Score {score}/{attempted}
        </p>
        <p className="text-slate-500 mb-2">Show the sign for the letter:</p>
        <div className="text-6xl font-black text-brand-600 mb-6">{currentLetter}</div>

        <div className="flex justify-center gap-3">
          <button
            onClick={submitAttempt}
            disabled={loading}
            className="bg-brand-600 hover:bg-brand-700 disabled:opacity-60 text-white font-semibold px-6 py-2.5 rounded-lg transition"
          >
            {loading ? "Scoring..." : "Submit Attempt"}
          </button>
          <button
            onClick={nextQuestion}
            className="bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold px-6 py-2.5 rounded-lg transition"
          >
            Skip →
          </button>
        </div>

        {error && (
          <div className="mt-5 text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-3 text-left">
            {error}
          </div>
        )}

        {result && (
          <div className="mt-6 text-left bg-slate-50 border border-slate-200 rounded-lg p-4">
            <div className="flex items-center justify-between mb-3">
              <span
                className={`text-sm font-semibold px-2.5 py-1 rounded-full ${
                  result.top_label === currentLetter
                    ? "bg-green-100 text-green-700"
                    : "bg-amber-100 text-amber-700"
                }`}
              >
                {result.top_label === currentLetter ? "Correct!" : "Try again"}
              </span>
              <span className="text-xs text-slate-400">
                processing_time: {result.processing_time.toFixed(4)}s
              </span>
            </div>
            <p className="text-sm text-slate-600 mb-2">
              Top prediction: <strong>{result.top_label}</strong> (
              {(result.top_confidence * 100).toFixed(1)}% confidence)
            </p>
            <ul className="space-y-1">
              {result.predictions.map((p) => (
                <li key={p.label} className="flex items-center gap-2 text-sm">
                  <span className="w-8 font-mono text-slate-500">{p.label}</span>
                  <div className="flex-1 bg-slate-200 rounded-full h-2">
                    <div
                      className="bg-brand-500 h-2 rounded-full"
                      style={{ width: `${p.confidence * 100}%` }}
                    />
                  </div>
                  <span className="w-12 text-right text-slate-500">
                    {(p.confidence * 100).toFixed(1)}%
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}
