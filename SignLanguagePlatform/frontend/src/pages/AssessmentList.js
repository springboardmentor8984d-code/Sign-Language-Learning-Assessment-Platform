import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { assessmentsApi } from "../api/client";

const DEFAULT_QUESTION_COUNT = 10;
const DEFAULT_PASSING_SCORE = 75;

export default function AssessmentList() {
  const [assignedAssessments, setAssignedAssessments] = useState(null);
  const [error, setError] = useState("");
  const [starting, setStarting] = useState(null); // "practice" | "picture" | null
  const navigate = useNavigate();

  useEffect(() => {
    assessmentsApi
      .listPublished()
      .then(({ data }) => setAssignedAssessments(data))
      .catch(() => setAssignedAssessments([]));
  }, []);

  const startQuickAssessment = async (assessmentType) => {
    setStarting(assessmentType);
    setError("");
    try {
      const { data } = await assessmentsApi.createSelfAssessment({
        question_count: DEFAULT_QUESTION_COUNT,
        passing_score: DEFAULT_PASSING_SCORE,
        assessment_type: assessmentType,
      });
      navigate(`/assessments/take/${data.id}`);
    } catch (err) {
      setError(err?.response?.data?.detail || "Could not start the assessment.");
      setStarting(null);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-8">
      <h1 className="text-2xl font-bold text-slate-800 mb-1">Test Your Sign Language Skills</h1>
      <p className="text-slate-500 text-sm mb-6">
        You'll be shown {DEFAULT_QUESTION_COUNT} gestures one at a time. Perform each one (or answer
        it), then get your score and, if you pass ({DEFAULT_PASSING_SCORE}%+), a certificate.
      </p>

      {error && (
        <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-3 mb-6">
          {error}
        </div>
      )}

      <div className="grid sm:grid-cols-2 gap-5 mb-10">
        <AssessmentOptionCard
          icon="🖐️"
          title="Practice-Based Assessment"
          description="Perform each sign in front of your camera. The AI evaluates your hand shape in real time -- no reference image is shown."
          badge="Uses Camera"
          badgeColor="bg-blue-100 text-blue-700"
          onClick={() => startQuickAssessment("practice")}
          loading={starting === "practice"}
        />
        <AssessmentOptionCard
          icon="🖼️"
          title="Picture-Based Assessment"
          description="You'll see a reference image of a sign and choose the correct letter from multiple-choice options."
          badge="Multiple Choice"
          badgeColor="bg-purple-100 text-purple-700"
          onClick={() => startQuickAssessment("picture")}
          loading={starting === "picture"}
        />
      </div>

      {assignedAssessments && assignedAssessments.length > 0 && (
        <div>
          <h2 className="font-semibold text-slate-700 text-sm uppercase tracking-wide mb-3">
            Assigned by Your Instructor
          </h2>
          <div className="grid sm:grid-cols-2 gap-4">
            {assignedAssessments.map((a) => (
              <div key={a.id} className="bg-white border border-slate-200 rounded-xl p-5">
                <div className="flex items-center justify-between mb-1">
                  <h3 className="font-semibold text-slate-800">{a.title}</h3>
                  <span
                    className={`text-xs font-bold px-2 py-0.5 rounded-full ${
                      a.type === "picture" ? "bg-purple-100 text-purple-700" : "bg-blue-100 text-blue-700"
                    }`}
                  >
                    {a.type === "picture" ? "Picture-Based" : "Practice-Based"}
                  </span>
                </div>
                <p className="text-sm text-slate-500 mb-3">{a.description}</p>
                <div className="flex items-center justify-between text-xs text-slate-400 mb-4">
                  <span>{a.question_count} questions</span>
                  <span>Passing: {a.passing_score}%</span>
                </div>
                <button
                  onClick={() => navigate(`/assessments/take/${a.id}`)}
                  className="w-full bg-slate-800 hover:bg-slate-900 text-white font-semibold py-2 rounded-lg transition text-sm"
                >
                  Start Assessment
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function AssessmentOptionCard({ icon, title, description, badge, badgeColor, onClick, loading }) {
  return (
    <div className="bg-white border-2 border-slate-200 hover:border-brand-300 rounded-2xl p-6 flex flex-col transition">
      <div className="flex items-center justify-between mb-3">
        <span className="text-4xl">{icon}</span>
        <span className={`text-xs font-bold px-2 py-1 rounded-full ${badgeColor}`}>{badge}</span>
      </div>
      <h3 className="font-bold text-lg text-slate-800 mb-2">{title}</h3>
      <p className="text-sm text-slate-500 mb-5 flex-1">{description}</p>
      <button
        onClick={onClick}
        disabled={loading}
        className="w-full bg-brand-600 hover:bg-brand-700 disabled:opacity-60 text-white font-semibold py-3 rounded-lg transition"
      >
        {loading ? "Starting..." : "Take Assessment"}
      </button>
    </div>
  );
}
