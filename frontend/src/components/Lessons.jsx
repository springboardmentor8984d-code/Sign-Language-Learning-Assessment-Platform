import { useEffect, useState } from "react";
import { api } from "../api.js";

export default function Lessons({ goToPractice }) {
  const [lessons, setLessons] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    api("/lessons")
      .then((list) => Promise.all(list.map((l) => api(`/lessons/${l.id}`))))
      .then(setLessons)
      .catch((e) => setError(e.message));
  }, []);

  if (error) {
    return (
      <div className="view">
        <h1 className="page-title">Lessons</h1>
        <p className="page-sub">Could not load lessons: {error}</p>
      </div>
    );
  }

  return (
    <div className="view">
      <h1 className="page-title">Lessons</h1>
      <p className="page-sub">Pick a sign to learn, then start practicing with your camera.</p>

      {!lessons ? (
        <p className="spinner-row">Loading…</p>
      ) : (
        lessons.map((lsn) => (
          <div className="card lesson-card" key={lsn.id} onClick={() => goToPractice(lsn.id)}>
            <div className="lesson-sign">{lsn.sign}</div>
            <div className="lesson-meta">
              <strong>{lsn.difficulty}</strong>
              <div className="lesson-desc">{lsn.description}</div>
            </div>
            <button className="btn btn-accent">Practice</button>
          </div>
        ))
      )}
    </div>
  );
}
