import { useEffect, useState } from "react";
import { api } from "../api.js";
import { EmptyState, ErrorState, LoadingState, Pagination } from "./shared/Widgets.jsx";

/**
 * AdminAssessments.jsx
 * -----------------------
 * Sprint 8 / Phase 37: administrator formal-assessment management -
 * create/activate/deactivate assessment definitions, manage items, and
 * review/revoke certificates. Follows the same create-form + card-list
 * pattern as AdminAssignments.jsx (Sprint 7) rather than inventing a
 * new admin UI style.
 */
export default function AdminAssessments({ showToast }) {
  const [section, setSection] = useState("assessments"); // "assessments" | "certificates"

  return (
    <div>
      <div className="action-row" style={{ marginBottom: 16 }}>
        <button
          className={"btn " + (section === "assessments" ? "btn-primary" : "btn-outline")}
          onClick={() => setSection("assessments")}
        >
          Assessments
        </button>
        <button
          className={"btn " + (section === "certificates" ? "btn-primary" : "btn-outline")}
          onClick={() => setSection("certificates")}
        >
          Certificates
        </button>
      </div>

      {section === "assessments" && <AssessmentsSection showToast={showToast} />}
      {section === "certificates" && <CertificatesSection showToast={showToast} />}
    </div>
  );
}

// ---------------------------------------------------------------------
// Assessments
// ---------------------------------------------------------------------

function AssessmentsSection({ showToast }) {
  const [assessments, setAssessments] = useState(null);
  const [courses, setCourses] = useState(null);
  const [error, setError] = useState(null);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [selectedId, setSelectedId] = useState(null);

  const [courseId, setCourseId] = useState("");
  const [title, setTitle] = useState("");
  const [passingScore, setPassingScore] = useState(70);
  const [maxAttempts, setMaxAttempts] = useState("");
  const [timeLimitMinutes, setTimeLimitMinutes] = useState("");

  function load(p = page) {
    setError(null);
    api(`/admin/assessments?page=${p}&page_size=20`)
      .then((res) => {
        setAssessments(res.assessments);
        setTotal(res.total);
        setPage(res.page);
      })
      .catch(setError);
    api("/courses").then(setCourses).catch(() => {});
  }

  useEffect(load, []);

  async function createAssessment() {
    if (!courseId || !title.trim()) {
      showToast?.("Course and title are required.", true);
      return;
    }
    try {
      await api("/admin/assessments", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          course_id: courseId,
          title: title.trim(),
          passing_score: Number(passingScore),
          max_attempts: maxAttempts === "" ? null : Number(maxAttempts),
          time_limit_seconds: timeLimitMinutes === "" ? null : Number(timeLimitMinutes) * 60,
        }),
      });
      showToast?.("Assessment created — add items before activating.");
      setTitle("");
      setMaxAttempts("");
      setTimeLimitMinutes("");
      load();
    } catch (e) {
      showToast?.(e.message, true);
    }
  }

  async function toggleActive(a) {
    try {
      await api(`/admin/assessments/${a.id}/status`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ is_active: !a.is_active }),
      });
      showToast?.(a.is_active ? "Assessment deactivated." : "Assessment activated.");
      load();
    } catch (e) {
      showToast?.(e.message, true);
    }
  }

  if (error) return <ErrorState error={error} onRetry={() => load()} />;
  if (!assessments || !courses) return <LoadingState />;

  if (selectedId) {
    const assessment = assessments.find((a) => a.id === selectedId);
    return (
      <AssessmentItemsEditor
        assessment={assessment}
        onBack={() => setSelectedId(null)}
        onChanged={load}
        showToast={showToast}
      />
    );
  }

  return (
    <div>
      <div className="card">
        <div className="stat-label">Create Assessment</div>
        <div className="action-row" style={{ marginTop: 10, flexWrap: "wrap" }}>
          <select className="text-input" value={courseId} onChange={(e) => setCourseId(e.target.value)}>
            <option value="">Select course…</option>
            {courses.map((c) => (
              <option key={c.id} value={c.id}>{c.title}</option>
            ))}
          </select>
          <input
            className="text-input" placeholder="Title" value={title}
            onChange={(e) => setTitle(e.target.value)}
          />
          <input
            className="text-input" type="number" min="0" max="100" style={{ width: 100 }}
            placeholder="Passing %" value={passingScore} onChange={(e) => setPassingScore(e.target.value)}
          />
          <input
            className="text-input" type="number" min="1" style={{ width: 130 }}
            placeholder="Max attempts" value={maxAttempts} onChange={(e) => setMaxAttempts(e.target.value)}
          />
          <input
            className="text-input" type="number" min="1" style={{ width: 130 }}
            placeholder="Time limit (min)" value={timeLimitMinutes} onChange={(e) => setTimeLimitMinutes(e.target.value)}
          />
          <button className="btn btn-primary" onClick={createAssessment}>Create</button>
        </div>
        <div style={{ fontSize: 12.5, color: "var(--muted)", marginTop: 8 }}>
          Leave max attempts / time limit blank for unlimited / untimed. New assessments start inactive —
          add items, then activate.
        </div>
      </div>

      <div className="section-title" style={{ marginTop: 20 }}>Assessments</div>
      {assessments.length === 0 ? (
        <EmptyState message="No assessments configured yet." />
      ) : (
        assessments.map((a) => (
          <div key={a.id} className="card lesson-card">
            <div>
              <strong>{a.title}</strong>
              <div className="lesson-desc">
                {a.items?.length ?? 0} item(s) · Passing {a.passing_score}
                {a.max_attempts ? ` · Max ${a.max_attempts} attempts` : " · Unlimited attempts"}
                {a.time_limit_seconds ? ` · ${Math.round(a.time_limit_seconds / 60)} min limit` : " · Untimed"}
              </div>
            </div>
            <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
              <span className={"tag" + (a.is_active ? " correct" : "")}>{a.is_active ? "Active" : "Inactive"}</span>
              <button className="btn btn-outline" onClick={() => setSelectedId(a.id)}>Manage Items</button>
              <button className="btn btn-outline" onClick={() => toggleActive(a)}>
                {a.is_active ? "Deactivate" : "Activate"}
              </button>
            </div>
          </div>
        ))
      )}
      <Pagination page={page} pageSize={20} total={total} onPageChange={load} />
    </div>
  );
}

function AssessmentItemsEditor({ assessment, onBack, onChanged, showToast }) {
  const [detail, setDetail] = useState(null);
  const [lessons, setLessons] = useState(null);
  const [lessonId, setLessonId] = useState("");
  const [weight, setWeight] = useState(1);

  function load() {
    api(`/admin/assessments/${assessment.id}`).then(setDetail).catch((e) => showToast?.(e.message, true));
  }

  useEffect(load, [assessment.id]);
  useEffect(() => {
    // Only statically-recognizable, AI-assessable lessons are offered -
    // the backend rejects anything else anyway (Phase 4), but filtering
    // here avoids a round-trip error for the common case.
    api("/lessons").then((all) => setLessons(all.filter((l) => l.recognition_available))).catch(() => setLessons([]));
  }, []);

  async function addItem() {
    if (!lessonId) return;
    try {
      await api(`/admin/assessments/${assessment.id}/items`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lesson_id: Number(lessonId), weight: Number(weight), is_required: true }),
      });
      showToast?.("Item added.");
      setLessonId("");
      setWeight(1);
      load();
      onChanged?.();
    } catch (e) {
      showToast?.(e.message, true);
    }
  }

  async function removeItem(itemId) {
    try {
      await api(`/admin/assessments/${assessment.id}/items/${itemId}`, { method: "DELETE" });
      showToast?.("Item removed.");
      load();
      onChanged?.();
    } catch (e) {
      showToast?.(e.message, true);
    }
  }

  if (!detail || !lessons) return <LoadingState />;

  return (
    <div>
      <button className="btn btn-outline" onClick={onBack} style={{ marginBottom: 16 }}>
        ← Back to Assessments
      </button>
      <div className="section-title" style={{ marginTop: 0 }}>{detail.title} — Items</div>

      <div className="card">
        <div className="action-row">
          <select className="text-input" value={lessonId} onChange={(e) => setLessonId(e.target.value)}>
            <option value="">Select sign…</option>
            {lessons.map((l) => (
              <option key={l.id} value={l.id}>{l.sign}</option>
            ))}
          </select>
          <input
            className="text-input" type="number" min="0.1" step="0.1" style={{ width: 100 }}
            placeholder="Weight" value={weight} onChange={(e) => setWeight(e.target.value)}
          />
          <button className="btn btn-primary" onClick={addItem}>Add Item</button>
        </div>
        {detail.items.length > 0 && (
          <div style={{ fontSize: 12.5, color: "var(--muted)", marginTop: 8 }}>
            Items can only be added/removed before this assessment has any attempts recorded against it.
          </div>
        )}
      </div>

      {detail.items.length === 0 ? (
        <EmptyState message="No items yet — add at least one sign before activating." />
      ) : (
        detail.items.map((item) => (
          <div key={item.id} className="list-row" style={{ padding: "10px 0" }}>
            <span>
              <strong className="mono">{item.sign}</strong>{" "}
              <span style={{ color: "var(--muted)" }}>weight {item.weight}{item.is_required ? "" : " · optional"}</span>
            </span>
            <button className="link-btn" onClick={() => removeItem(item.id)}>Remove</button>
          </div>
        ))
      )}
    </div>
  );
}

// ---------------------------------------------------------------------
// Certificates
// ---------------------------------------------------------------------

function CertificatesSection({ showToast }) {
  const [certificates, setCertificates] = useState(null);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [error, setError] = useState(null);
  const [revokeTarget, setRevokeTarget] = useState(null);
  const [reason, setReason] = useState("");

  function load(p = page) {
    setError(null);
    api(`/admin/certificates?page=${p}&page_size=20`)
      .then((res) => {
        setCertificates(res.certificates);
        setTotal(res.total);
        setPage(res.page);
      })
      .catch(setError);
  }

  useEffect(load, []);

  async function submitRevoke() {
    if (!reason.trim()) {
      showToast?.("A revocation reason is required.", true);
      return;
    }
    try {
      await api(`/admin/certificates/${revokeTarget.id}/revoke`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reason: reason.trim() }),
      });
      showToast?.("Certificate revoked.");
      setRevokeTarget(null);
      setReason("");
      load();
    } catch (e) {
      showToast?.(e.message, true);
    }
  }

  if (error) return <ErrorState error={error} onRetry={() => load()} />;
  if (!certificates) return <LoadingState />;

  return (
    <div>
      {revokeTarget && (
        <div className="card" style={{ borderColor: "var(--coral)", marginBottom: 16 }}>
          <div className="stat-label">Revoke {revokeTarget.certificate_number}</div>
          <div className="action-row" style={{ marginTop: 10 }}>
            <input
              className="text-input" style={{ flex: 1 }} placeholder="Revocation reason (required)"
              value={reason} onChange={(e) => setReason(e.target.value)}
            />
            <button className="btn btn-primary" onClick={submitRevoke}>Confirm Revoke</button>
            <button className="btn btn-outline" onClick={() => { setRevokeTarget(null); setReason(""); }}>Cancel</button>
          </div>
        </div>
      )}

      {certificates.length === 0 ? (
        <EmptyState message="No certificates issued yet." />
      ) : (
        certificates.map((c) => (
          <div key={c.id} className="card lesson-card">
            <div>
              <strong>{c.certificate_number}</strong>
              <div className="lesson-desc">
                {c.course_title || c.course_id} · Issued {new Date(c.issued_at).toLocaleDateString()}
                {c.performance_score != null && ` · Score ${c.performance_score.toFixed(0)}/100`}
              </div>
              {c.status === "REVOKED" && (
                <div style={{ marginTop: 4, fontSize: 12.5, color: "var(--coral)" }}>
                  Revoked{c.revocation_reason ? `: ${c.revocation_reason}` : ""}
                </div>
              )}
            </div>
            <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
              <span className={"tag" + (c.status === "ACTIVE" ? " correct" : " incorrect")}>{c.status}</span>
              {c.status === "ACTIVE" && (
                <button className="btn btn-outline" onClick={() => { setRevokeTarget(c); setReason(""); }}>
                  Revoke
                </button>
              )}
            </div>
          </div>
        ))
      )}
      <Pagination page={page} pageSize={20} total={total} onPageChange={load} />
    </div>
  );
}
