import { useEffect, useState } from "react";
import { api } from "../api.js";

/**
 * Sprint 2 / Phase 10-11: replaces the old flat A-E lesson list with a
 * proper Course -> Module -> Lesson browsing flow, reusing the same
 * card/button/tag styling as the rest of the app (no redesign - see
 * styles.css's existing .card, .tag, .btn-* classes).
 *
 * Internal navigation is just React state (courseId/moduleId/lessonId),
 * matching how App.jsx already switches top-level views with a plain
 * string - no router was introduced for this.
 */
export default function Courses({ goToPractice, showToast }) {
  const [courses, setCourses] = useState(null);
  const [courseId, setCourseId] = useState(null);
  const [moduleId, setModuleId] = useState(null);
  const [lessonId, setLessonId] = useState(null);

  useEffect(() => {
    api("/courses").then(setCourses).catch(() => setCourses([]));
  }, []);

  if (lessonId) {
    return (
      <LessonDetail
        lessonId={lessonId}
        onBack={() => setLessonId(null)}
        goToPractice={goToPractice}
        showToast={showToast}
      />
    );
  }

  if (moduleId) {
    return <ModuleView moduleId={moduleId} onBack={() => setModuleId(null)} onPickLesson={setLessonId} />;
  }

  if (courseId) {
    return <CourseView courseId={courseId} onBack={() => setCourseId(null)} onPickModule={setModuleId} />;
  }

  return (
    <div className="view">
      <h1 className="page-title">Courses</h1>
      <p className="page-sub">Pick a course to start learning.</p>
      {courses === null ? (
        <p className="spinner-row">Loading…</p>
      ) : (
        courses.map((c) => (
          <div
            className="card lesson-card"
            key={c.id}
            style={{ cursor: c.is_active ? "pointer" : "default", opacity: c.is_active ? 1 : 0.6 }}
            onClick={() => c.is_active && setCourseId(c.id)}
          >
            <div>
              <strong>{c.title}</strong>
              <div className="lesson-desc">{c.description}</div>
            </div>
            <span className={"tag" + (c.is_active ? " correct" : "")}>
              {c.is_active ? `${c.lesson_count} lessons` : "Coming soon"}
            </span>
          </div>
        ))
      )}
    </div>
  );
}

function CourseView({ courseId, onBack, onPickModule }) {
  const [course, setCourse] = useState(null);

  useEffect(() => {
    api(`/courses/${courseId}`).then(setCourse).catch(() => setCourse(null));
  }, [courseId]);

  if (!course) return <p className="spinner-row">Loading…</p>;

  return (
    <div className="view">
      <button className="btn btn-outline" onClick={onBack} style={{ marginBottom: 18 }}>
        ← Courses
      </button>
      <h1 className="page-title">{course.title}</h1>
      <p className="page-sub">{course.description}</p>
      {course.modules.map((m) => (
        <div className="card lesson-card" key={m.id} onClick={() => onPickModule(m.id)}>
          <div>
            <strong>{m.title}</strong>
            <div className="lesson-desc">{m.description}</div>
          </div>
          <span className="tag">{m.lessons.length} letters</span>
        </div>
      ))}
    </div>
  );
}

function ModuleView({ moduleId, onBack, onPickLesson }) {
  const [lessons, setLessons] = useState(null);

  useEffect(() => {
    api(`/modules/${moduleId}/lessons`).then(setLessons).catch(() => setLessons([]));
  }, [moduleId]);

  if (!lessons) return <p className="spinner-row">Loading…</p>;

  return (
    <div className="view">
      <button className="btn btn-outline" onClick={onBack} style={{ marginBottom: 18 }}>
        ← Back
      </button>
      <h1 className="page-title">Letters</h1>
      <p className="page-sub">Tap a letter to learn it. Letters marked "Available for Practice" support live AI feedback.</p>
      <div className="action-row">
        {lessons.map((l) => (
          <div
            key={l.id}
            className="card"
            style={{ width: 140, cursor: "pointer", textAlign: "center" }}
            onClick={() => onPickLesson(l.id)}
          >
            <div style={{ fontSize: 34, fontFamily: "var(--mono)" }}>{l.sign}</div>
            <div style={{ marginTop: 8 }}>
              <span className={"tag" + (l.recognition_available ? " correct" : "")}>
                {l.recognition_available ? "Available for Practice" : "Learning Only"}
              </span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function LessonDetail({ lessonId, onBack, goToPractice, showToast }) {
  const [lesson, setLesson] = useState(null);

  useEffect(() => {
    setLesson(null);
    api(`/lessons/${lessonId}`).then((l) => {
      setLesson(l);
      // Phase 15: opening the detail view is the "viewed" signal that
      // drives content completion for signs that can't be AI-practiced.
      api(`/lessons/${lessonId}/view`, { method: "POST" }).catch(() => {});
    });
  }, [lessonId]);

  if (!lesson) return <p className="spinner-row">Loading…</p>;

  return (
    <div className="view">
      <button className="btn btn-outline" onClick={onBack} style={{ marginBottom: 18 }}>
        ← Back
      </button>
      <h1 className="page-title">{lesson.title}</h1>
      <p className="page-sub">{lesson.meaning}</p>

      <div className="card">
        <div className="stat-label">Hand-shape</div>
        <p style={{ marginTop: 6, fontSize: 14, lineHeight: 1.6 }}>{lesson.description}</p>

        {lesson.instructions?.length > 0 && (
          <>
            <div className="stat-label" style={{ marginTop: 16 }}>
              Step by step
            </div>
            <ol style={{ marginTop: 8, paddingLeft: 20, fontSize: 14, lineHeight: 1.8 }}>
              {lesson.instructions.map((step, i) => (
                <li key={i}>{step}</li>
              ))}
            </ol>
          </>
        )}

        <div style={{ marginTop: 16, display: "flex", gap: 10, flexWrap: "wrap" }}>
          <span className="tag">{lesson.difficulty}</span>
          <span className={"tag" + (lesson.recognition_available ? " correct" : "")}>
            {lesson.recognition_mode === "dynamic" ? "Motion sign" : "Static sign"}
          </span>
          <span className={"tag" + (lesson.recognition_available ? " correct" : "")}>
            {lesson.recognition_available ? "Available for Practice" : "Learning Only"}
          </span>
        </div>

        {lesson.learning_objectives?.length > 0 && (
          <>
            <div className="stat-label" style={{ marginTop: 16 }}>
              You'll be able to
            </div>
            <ul style={{ marginTop: 8, paddingLeft: 20, fontSize: 14, lineHeight: 1.8 }}>
              {lesson.learning_objectives.map((o) => (
                <li key={o.id}>{o.description}</li>
              ))}
            </ul>
          </>
        )}
      </div>

      <div className="action-row">
        {lesson.recognition_available ? (
          <button className="btn btn-accent" onClick={() => goToPractice(lesson.id)}>
            Start Practice
          </button>
        ) : (
          <button
            className="btn btn-outline"
            disabled
            title="This sign requires motion-based recognition, which the current model doesn't support yet."
          >
            AI Practice Not Available (Motion Sign)
          </button>
        )}
      </div>
    </div>
  );
}
