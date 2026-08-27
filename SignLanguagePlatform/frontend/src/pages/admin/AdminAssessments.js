import React, { useEffect, useState } from "react";
import { assessmentsApi } from "../../api/client";

const ALPHABET = Array.from({ length: 26 }, (_, i) => String.fromCharCode(65 + i));

export default function AdminAssessments() {
  const [tab, setTab] = useState("list"); // list | practice | picture | results
  const [assessments, setAssessments] = useState(null);
  const [error, setError] = useState("");
  const [resultsFor, setResultsFor] = useState(null);

  const refresh = () => {
    assessmentsApi
      .adminList()
      .then(({ data }) => setAssessments(data))
      .catch(() => setError("Could not load assessments."));
  };

  useEffect(refresh, []);

  const handlePublishToggle = async (a) => {
    try {
      if (a.status === "published") {
        await assessmentsApi.unpublish(a.id);
      } else {
        await assessmentsApi.publish(a.id);
      }
      refresh();
    } catch (err) {
      setError(err?.response?.data?.detail || "Could not update assessment status.");
    }
  };

  const handleDelete = async (a) => {
    if (!window.confirm(`Delete "${a.title}"? This cannot be undone.`)) return;
    await assessmentsApi.remove(a.id);
    refresh();
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
      <h1 className="text-2xl font-bold text-slate-800 mb-1">Assessment Management</h1>
      <p className="text-slate-500 text-sm mb-6">Create, publish, and review picture-based or practice-based assessments.</p>

      <div className="flex gap-1 bg-slate-100 rounded-lg p-1 mb-6 w-fit">
        {[
          ["list", "All Assessments"],
          ["practice", "Create Practice-Based"],
          ["picture", "Create Picture-Based"],
        ].map(([key, label]) => (
          <button
            key={key}
            onClick={() => setTab(key)}
            className={`px-4 py-2 text-sm font-semibold rounded-md transition ${
              tab === key ? "bg-white shadow text-brand-700" : "text-slate-500"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {error && (
        <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-3 mb-4">
          {error}
        </div>
      )}

      {tab === "list" && (
        <AssessmentTable
          assessments={assessments}
          onPublishToggle={handlePublishToggle}
          onDelete={handleDelete}
          onViewResults={(a) => {
            setResultsFor(a);
            setTab("results");
          }}
        />
      )}

      {tab === "practice" && (
        <CreatePracticeForm
          onCreated={() => {
            refresh();
            setTab("list");
          }}
          setError={setError}
        />
      )}

      {tab === "picture" && (
        <CreatePictureForm
          onCreated={() => {
            refresh();
            setTab("list");
          }}
          setError={setError}
        />
      )}

      {tab === "results" && resultsFor && <AssessmentResultsView assessment={resultsFor} onBack={() => setTab("list")} />}
    </div>
  );
}

function AssessmentTable({ assessments, onPublishToggle, onDelete, onViewResults }) {
  if (assessments === null) return <p className="text-slate-400 text-sm">Loading...</p>;
  if (assessments.length === 0) return <p className="text-slate-400 text-sm">No assessments created yet.</p>;

  return (
    <div className="bg-white border border-slate-200 rounded-xl overflow-x-auto">
      <table className="w-full text-sm">
        <thead className="bg-slate-50 text-slate-500 text-xs uppercase">
          <tr>
            <th className="text-left px-4 py-3">Title</th>
            <th className="text-left px-4 py-3">Type</th>
            <th className="text-right px-4 py-3">Questions</th>
            <th className="text-right px-4 py-3">Passing</th>
            <th className="text-left px-4 py-3">Status</th>
            <th className="text-right px-4 py-3">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {assessments.map((a) => (
            <tr key={a.id}>
              <td className="px-4 py-3 font-medium text-slate-800">{a.title}</td>
              <td className="px-4 py-3 capitalize text-slate-500">{a.type}</td>
              <td className="px-4 py-3 text-right">{a.question_count}</td>
              <td className="px-4 py-3 text-right">{a.passing_score}%</td>
              <td className="px-4 py-3">
                <span
                  className={`text-xs font-bold px-2 py-0.5 rounded-full ${
                    a.status === "published" ? "bg-emerald-100 text-emerald-700" : "bg-slate-100 text-slate-500"
                  }`}
                >
                  {a.status}
                </span>
              </td>
              <td className="px-4 py-3 text-right space-x-2 whitespace-nowrap">
                <button onClick={() => onViewResults(a)} className="text-brand-600 hover:underline text-xs font-semibold">
                  Results
                </button>
                <button onClick={() => onPublishToggle(a)} className="text-slate-600 hover:underline text-xs font-semibold">
                  {a.status === "published" ? "Unpublish" : "Publish"}
                </button>
                <button onClick={() => onDelete(a)} className="text-rose-600 hover:underline text-xs font-semibold">
                  Delete
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function CreatePracticeForm({ onCreated, setError }) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [gestures, setGestures] = useState([]);
  const [passingScore, setPassingScore] = useState(75);
  const [saving, setSaving] = useState(false);

  const toggleGesture = (letter) => {
    setGestures((prev) => (prev.includes(letter) ? prev.filter((g) => g !== letter) : [...prev, letter]));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      await assessmentsApi.createPractice({
        title,
        description,
        gestures,
        passing_score: passingScore,
      });
      onCreated();
    } catch (err) {
      setError(err?.response?.data?.detail || "Could not create assessment.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="bg-white border border-slate-200 rounded-xl p-6 space-y-4 max-w-2xl">
      <TextField label="Title" value={title} onChange={setTitle} placeholder="ASL Beginner Test" />
      <TextField label="Description" value={description} onChange={setDescription} textarea />

      <div>
        <label className="block text-xs font-semibold text-slate-500 uppercase mb-2">
          Select Gestures ({gestures.length} selected)
        </label>
        <div className="grid grid-cols-7 sm:grid-cols-[repeat(13,minmax(0,1fr))] gap-2">
          {ALPHABET.map((letter) => (
            <button
              type="button"
              key={letter}
              onClick={() => toggleGesture(letter)}
              className={`h-10 rounded-lg font-bold text-sm transition ${
                gestures.includes(letter) ? "bg-brand-600 text-white" : "bg-slate-100 text-slate-500"
              }`}
            >
              {letter}
            </button>
          ))}
        </div>
      </div>

      <NumberField label="Passing Score (%)" value={passingScore} onChange={setPassingScore} min={0} max={100} />

      <button
        type="submit"
        disabled={saving || gestures.length === 0 || !title}
        className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-semibold px-6 py-2.5 rounded-lg transition"
      >
        {saving ? "Creating..." : "Create Assessment"}
      </button>
    </form>
  );
}

function CreatePictureForm({ onCreated, setError }) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [questions, setQuestions] = useState([{ image_label: "A", options: ["A", "B", "C", "D"] }]);
  const [passingScore, setPassingScore] = useState(70);
  const [saving, setSaving] = useState(false);

  const addQuestion = () => setQuestions((q) => [...q, { image_label: "A", options: ["A", "B", "C", "D"] }]);
  const removeQuestion = (i) => setQuestions((q) => q.filter((_, idx) => idx !== i));
  const updateQuestion = (i, field, value) =>
    setQuestions((q) => q.map((item, idx) => (idx === i ? { ...item, [field]: value } : item)));

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      await assessmentsApi.createPicture({
        title,
        description,
        questions,
        passing_score: passingScore,
      });
      onCreated();
    } catch (err) {
      setError(err?.response?.data?.detail || "Could not create assessment.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="bg-white border border-slate-200 rounded-xl p-6 space-y-4 max-w-2xl">
      <TextField label="Title" value={title} onChange={setTitle} placeholder="ASL Picture Quiz" />
      <TextField label="Description" value={description} onChange={setDescription} textarea />

      <div className="space-y-3">
        <label className="block text-xs font-semibold text-slate-500 uppercase">Questions</label>
        {questions.map((q, i) => (
          <div key={i} className="border border-slate-200 rounded-lg p-3 flex items-center gap-3">
            <select
              value={q.image_label}
              onChange={(e) => updateQuestion(i, "image_label", e.target.value)}
              className="rounded-lg border border-slate-300 px-2 py-1.5 text-sm font-bold"
            >
              {ALPHABET.map((l) => (
                <option key={l} value={l}>
                  {l}
                </option>
              ))}
            </select>
            <input
              value={q.options.join(",")}
              onChange={(e) =>
                updateQuestion(
                  i,
                  "options",
                  e.target.value.split(",").map((s) => s.trim().toUpperCase())
                )
              }
              placeholder="Options e.g. A,B,C,D"
              className="flex-1 rounded-lg border border-slate-300 px-2 py-1.5 text-sm"
            />
            <button type="button" onClick={() => removeQuestion(i)} className="text-rose-500 text-xs font-semibold">
              Remove
            </button>
          </div>
        ))}
        <button type="button" onClick={addQuestion} className="text-brand-600 text-sm font-semibold">
          + Add Question
        </button>
      </div>

      <NumberField label="Passing Score (%)" value={passingScore} onChange={setPassingScore} min={0} max={100} />

      <button
        type="submit"
        disabled={saving || questions.length === 0 || !title}
        className="bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-semibold px-6 py-2.5 rounded-lg transition"
      >
        {saving ? "Creating..." : "Create Assessment"}
      </button>
    </form>
  );
}

function AssessmentResultsView({ assessment, onBack }) {
  const [results, setResults] = useState(null);

  useEffect(() => {
    assessmentsApi.results(assessment.id).then(({ data }) => setResults(data));
  }, [assessment.id]);

  return (
    <div>
      <button onClick={onBack} className="text-sm text-brand-600 font-semibold mb-4">
        ← Back to all assessments
      </button>
      <h2 className="font-semibold text-slate-800 text-lg mb-4">Results: {assessment.title}</h2>
      {results === null ? (
        <p className="text-slate-400 text-sm">Loading...</p>
      ) : results.results.length === 0 ? (
        <p className="text-slate-400 text-sm">No attempts yet.</p>
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-slate-500 text-xs uppercase">
              <tr>
                <th className="text-left px-4 py-3">Learner</th>
                <th className="text-right px-4 py-3">Score</th>
                <th className="text-left px-4 py-3">Status</th>
                <th className="text-left px-4 py-3">Completed</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {results.results.map((r) => (
                <tr key={r.attempt_id}>
                  <td className="px-4 py-3 font-medium text-slate-800">{r.learner_name}</td>
                  <td className="px-4 py-3 text-right">{r.score?.toFixed(1)}%</td>
                  <td className="px-4 py-3">
                    <span className={`text-xs font-bold px-2 py-0.5 rounded-full ${r.passed ? "bg-emerald-100 text-emerald-700" : "bg-rose-100 text-rose-700"}`}>
                      {r.passed ? "PASS" : "FAIL"}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-slate-500">{new Date(r.completed_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function TextField({ label, value, onChange, placeholder, textarea }) {
  return (
    <div>
      <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">{label}</label>
      {textarea ? (
        <textarea
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
          rows={2}
          className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
      ) : (
        <input
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder={placeholder}
          className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
      )}
    </div>
  );
}

function NumberField({ label, value, onChange, min, max }) {
  return (
    <div className="max-w-xs">
      <label className="block text-xs font-semibold text-slate-500 uppercase mb-1">{label}</label>
      <input
        type="number"
        min={min}
        max={max}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
      />
    </div>
  );
}
