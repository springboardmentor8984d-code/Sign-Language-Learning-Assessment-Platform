import { useEffect, useState } from "react";
import { api } from "../api.js";
import { LoadingState, ErrorState } from "./shared/Widgets.jsx";

export default function AdminCourses({ showToast }) {
  const [courses, setCourses] = useState(null);
  const [error, setError] = useState(null);

  function load() {
    setError(null);
    api("/admin/courses").then(setCourses).catch(setError);
  }

  useEffect(load, []);

  async function toggleStatus(course) {
    try {
      await api(`/admin/courses/${course.id}/status?is_active=${!course.is_active}`, { method: "PATCH" });
      showToast?.(`${course.title} ${!course.is_active ? "activated" : "deactivated"}.`);
      load();
    } catch (e) {
      showToast?.(e.message, true);
    }
  }

  if (error) return <ErrorState error={error} onRetry={load} />;
  if (!courses) return <LoadingState />;

  return (
    <div>
      <p className="page-sub">
        Content configuration only — AI recognition support always comes from the deployed model,
        never from editing here.
      </p>
      {courses.map((c) => (
        <div key={c.id} className="card lesson-card">
          <div>
            <strong>{c.title}</strong>
            <div className="lesson-desc">{c.category} · {c.module_count} modules</div>
          </div>
          <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
            <span className={"tag" + (c.is_active ? " correct" : "")}>{c.is_active ? "Active" : "Inactive"}</span>
            <button className="btn btn-outline" onClick={() => toggleStatus(c)}>
              {c.is_active ? "Deactivate" : "Activate"}
            </button>
          </div>
        </div>
      ))}
    </div>
  );
}
