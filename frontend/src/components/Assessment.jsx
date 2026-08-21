import { useEffect, useRef, useState } from "react";
import { api } from "../api.js";

const LIVE_POLL_MS = 500;
const LIVE_JPEG_QUALITY = 0.65;

const CAPTURE_STATE_LABELS = {
  NO_PERSON: "No person detected",
  MULTIPLE_PEOPLE: "More than one person in frame",
  NO_HAND: "No hand detected",
  PARTIAL_HAND: "Hand partially out of frame",
  UNSTABLE: "Hold the sign steadier",
  LOW_CONFIDENCE: "Capture unclear — try again",
};

/**
 * Assessment.jsx
 * ----------------
 * Sprint 8 / Phase 32-35: the learner-facing formal assessment flow -
 * distinct from Practice.jsx (this is a controlled exam, not free-form
 * retryable practice - see docs/formal_assessment.md §Practice vs
 * Formal Assessment). Reuses the SAME camera-capture UI pattern
 * Practice.jsx already established (camera-panel/live-overlay/
 * live-metrics classes, canvas->blob capture) rather than inventing a
 * second camera UX, but the underlying request flow is entirely
 * different: every score/pass-fail number shown here comes back from
 * the backend response, never computed or asserted by this component.
 *
 * Flow: course assessments -> instructions -> start -> item capture
 * (one at a time) -> submit -> result -> certificate eligibility.
 */
export default function Assessment({ courseId = "asl-alphabet-fundamentals", goToCertificates, showToast }) {
  const [assessments, setAssessments] = useState(null);
  const [selected, setSelected] = useState(null); // assessment info (from /assessments/for-course or /assessments/:id)
  const [history, setHistory] = useState(null);
  const [attempt, setAttempt] = useState(null); // the started-attempt payload (items, attempt_id, expires_at, ...)
  const [currentItemIndex, setCurrentItemIndex] = useState(0);
  const [result, setResult] = useState(null); // final submitted result
  const [eligibility, setEligibility] = useState(null);
  const [submittingItem, setSubmittingItem] = useState(false);
  const [finalizing, setFinalizing] = useState(false);
  const [captureNote, setCaptureNote] = useState(null); // last capture-rejected message (Phase 8: minimal feedback only)

  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const liveIntervalRef = useRef(null);
  const liveInFlightRef = useRef(false);
  const mountedRef = useRef(true);
  const [live, setLive] = useState(null);
  const lastStableBlobRef = useRef(null); // the exact frame that last showed "stable" in the live overlay

  useEffect(() => {
    mountedRef.current = true;
    api(`/assessments/for-course/${courseId}`)
      .then((r) => setAssessments(r.assessments))
      .catch(() => setAssessments([]));
    return () => {
      mountedRef.current = false;
      stopLiveLoop();
      streamRef.current?.getTracks().forEach((t) => t.stop());
    };
  }, [courseId]);

  function stopLiveLoop() {
    if (liveIntervalRef.current) {
      clearInterval(liveIntervalRef.current);
      liveIntervalRef.current = null;
    }
  }

  async function pickAssessment(a) {
    const [info, historyRes] = await Promise.all([
      api(`/assessments/${a.id}`),
      api(`/assessments/${a.id}/attempts`),
    ]);
    setSelected(info);
    setHistory(historyRes.attempts);
    setResult(null);
    setAttempt(null);
  }

  async function startAssessment() {
    try {
      const started = await api(`/assessments/${selected.id}/attempts`, { method: "POST" });
      setAttempt(started);
      setCurrentItemIndex(started.items.findIndex((i) => !i.completed) ?? 0);
      setResult(null);
      setCaptureNote(null);
      await startCameraAndItem(started, started.items.findIndex((i) => !i.completed));
    } catch (e) {
      showToast?.("Could not start assessment: " + e.message, true);
    }
  }

  async function startCameraAndItem(currentAttempt, itemIndex) {
    if (itemIndex < 0 || itemIndex >= currentAttempt.items.length) return;
    const item = currentAttempt.items[itemIndex];

    if (!streamRef.current) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: true });
        streamRef.current = stream;
        if (videoRef.current) videoRef.current.srcObject = stream;
      } catch (e) {
        showToast?.("Could not access webcam: " + e.message, true);
        return;
      }
    }

    try {
      await api(`/assessments/attempts/${currentAttempt.attempt_id}/items/${item.assessment_item_id}/start`, { method: "POST" });
      setCaptureNote(null);
      startLiveLoop(currentAttempt.attempt_id, item.assessment_item_id);
    } catch (e) {
      showToast?.(e.message, true);
    }
  }

  function startLiveLoop(attemptId, itemId) {
    stopLiveLoop();
    lastStableBlobRef.current = null; // new item - any previous cached frame is for the old sign, never reusable
    liveIntervalRef.current = setInterval(() => runLiveFrame(attemptId, itemId), LIVE_POLL_MS);
  }

  async function runLiveFrame(attemptId, itemId) {
    const video = videoRef.current;
    if (!video || video.readyState < 2 || liveInFlightRef.current) return;
    liveInFlightRef.current = true;

    const canvas = document.createElement("canvas");
    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);

    canvas.toBlob(async (blob) => {
      const formData = new FormData();
      formData.append("file", blob, "live.jpg");
      try {
        const r = await api(`/assessments/attempts/${attemptId}/items/${itemId}/live-frame`, { method: "POST", body: formData });
        if (mountedRef.current) setLive(r);
        // Cache the exact frame that produced a "stable" reading, so
        // Capture can submit THIS frame instead of a brand-new one shot
        // at click time - closes the gap where the hand moves slightly
        // between what the learner saw as "stable" and what gets submitted.
        // Re-encoded at submit-quality (0.92) rather than reusing the
        // low-quality live-polling blob (0.65) - the live loop's quality
        // is fine for the continuous overlay, but was too lossy for the
        // single-shot classifier confidence check on actual submission.
        // Only re-encoded on stable frames (not every poll), so this
        // adds negligible overhead.
        if (r.frame_status === "ok" && r.stable_gesture) {
          canvas.toBlob((hqBlob) => {
            lastStableBlobRef.current = hqBlob;
          }, "image/jpeg", 0.92);
        }
      } catch (_) {
        // transient - don't spam the UI during continuous polling
      } finally {
        liveInFlightRef.current = false;
      }
    }, "image/jpeg", LIVE_JPEG_QUALITY);
  }

  async function captureItem() {
    const video = videoRef.current;
    if (!video || !attempt) return;
    const item = attempt.items[currentItemIndex];

    // Stop live-polling BEFORE submitting - the backend reads stability
    // straight off the live session's rolling state (see
    // formal_assessment_service.py submit_item -> rt_session.get_stability_score()),
    // not off the submitted image itself. If the live loop keeps firing
    // while a submit is in flight, a fresh live-frame call can reset
    // that session's stability window at the exact moment the backend
    // reads it, so a genuinely "5/5 stable" capture still gets rejected
    // as UNSTABLE. Stopping first removes that race entirely.
    stopLiveLoop();

    // Prefer the exact frame that last showed "stable" in the live
    // overlay over grabbing a brand-new one right now - the learner
    // clicked because THAT frame looked right, and a fresh frame taken
    // at click time can catch a slight hand movement the overlay never
    // showed. Consume it (one-shot) so a rejected/used frame is never
    // silently resubmitted - the next capture always needs a fresh
    // "stable" reading.
    const cachedBlob = lastStableBlobRef.current;
    lastStableBlobRef.current = null;

    async function withCaptureBlob(blob) {
      const formData = new FormData();
      formData.append("file", blob, "capture.jpg");
      try {
        const r = await api(
          `/assessments/attempts/${attempt.attempt_id}/items/${item.assessment_item_id}/submit`,
          { method: "POST", body: formData }
        );
        if (r.accepted) {
          setCaptureNote(null);
          const updatedItems = attempt.items.map((it, idx) => (idx === currentItemIndex ? { ...it, completed: true } : it));
          const updatedAttempt = { ...attempt, items: updatedItems };
          setAttempt(updatedAttempt);

          const nextIndex = updatedItems.findIndex((it) => !it.completed);
          if (nextIndex === -1) {
            showToast?.("All items captured — ready to submit.");
          } else {
            setCurrentItemIndex(nextIndex);
            setLive(null);
            await startCameraAndItem(updatedAttempt, nextIndex);
          }
        } else {
          // Phase 8: minimal capture-status feedback only, no detailed correction yet.
          setCaptureNote(CAPTURE_STATE_LABELS[r.state] || r.message);
          // Rejected - the item is still open for another try, so resume
          // live polling (it was stopped above before the submit call).
          startLiveLoop(attempt.attempt_id, item.assessment_item_id);
        }
      } catch (e) {
        showToast?.("Capture failed: " + e.message, true);
        // Request itself failed (network/etc.) - same reasoning, resume
        // polling so the learner isn't stuck on a frozen overlay.
        startLiveLoop(attempt.attempt_id, item.assessment_item_id);
      } finally {
        setSubmittingItem(false);
      }
    }

    setSubmittingItem(true);
    if (cachedBlob) {
      await withCaptureBlob(cachedBlob);
    } else {
      // No cached "stable" frame yet (e.g. clicked before the overlay
      // ever reported stable) - fall back to the old behavior of
      // grabbing whatever's on screen right now.
      const canvas = document.createElement("canvas");
      canvas.width = video.videoWidth || 640;
      canvas.height = video.videoHeight || 480;
      canvas.getContext("2d").drawImage(video, 0, 0, canvas.width, canvas.height);
      canvas.toBlob(withCaptureBlob, "image/jpeg", 0.92);
    }
  }

  async function finalizeAttempt() {
    setFinalizing(true);
    try {
      const finalResult = await api(`/assessments/attempts/${attempt.attempt_id}/submit`, { method: "POST" });
      setResult(finalResult);
      stopLiveLoop();
      streamRef.current?.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
      setAttempt(null);

      const elig = await api(`/certificates/eligibility/${courseId}`);
      setEligibility(elig);

      const historyRes = await api(`/assessments/${selected.id}/attempts`);
      setHistory(historyRes.attempts);
    } catch (e) {
      showToast?.("Could not submit assessment: " + e.message, true);
    } finally {
      setFinalizing(false);
    }
  }

  async function issueCertificate() {
    try {
      await api(`/certificates/issue/${courseId}`, { method: "POST" });
      showToast?.("Certificate issued! See My Certificates.");
      goToCertificates?.();
    } catch (e) {
      showToast?.(e.message, true);
    }
  }

  function backToList() {
    stopLiveLoop();
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    setSelected(null);
    setAttempt(null);
    setResult(null);
    setEligibility(null);
  }

  // ---------------- Render: assessment picker ----------------
  if (!selected) {
    return (
      <div className="view">
        <h1 className="page-title">Final Assessment</h1>
        <p className="page-sub">
          A controlled exam, separate from Practice — your score here is calculated entirely by the
          server from your camera captures and counts toward course certification.
        </p>
        {assessments === null ? (
          <p className="spinner-row">Loading…</p>
        ) : assessments.length === 0 ? (
          <div className="card" style={{ textAlign: "center", color: "var(--muted)", padding: 28 }}>
            No formal assessment is currently active for this course.
          </div>
        ) : (
          assessments.map((a) => (
            <div className="card lesson-card" key={a.id} onClick={() => pickAssessment(a)} style={{ cursor: "pointer" }}>
              <div>
                <strong>{a.title}</strong>
                <div className="lesson-desc">{a.description}</div>
              </div>
              <span className="tag">{a.item_count} items</span>
            </div>
          ))
        )}
      </div>
    );
  }

  // ---------------- Render: result ----------------
  if (result) {
    return (
      <div className="view">
        <h1 className="page-title">Assessment Result</h1>
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <div className="stat-value">{result.score != null ? result.score.toFixed(0) : "—"} / 100</div>
            <span className={"result-badge " + (result.passed ? "correct" : "incorrect")}>
              {result.passed ? "✓ Passed" : "✗ Not passed"}
            </span>
          </div>
          <div style={{ marginTop: 10, fontSize: 13, color: "var(--muted)" }}>
            Attempt #{result.attempt_number} · Passing score: {result.passing_score} · Duration: {Math.round(result.duration_seconds)}s
          </div>

          {result.item_results?.length > 0 && (
            <>
              <div className="section-title">Per-sign detail</div>
              {result.item_results.map((r) => (
                <div className="feedback-line" key={r.assessment_item_id}>
                  <strong className="mono">{r.expected_gesture}</strong>
                  {" → "}
                  <span className="mono">{r.predicted_gesture || "—"}</span>
                  {"  "}
                  <span className={"result-badge " + (r.is_correct ? "correct" : "incorrect")}>
                    {r.is_correct ? "correct" : "missed"}
                  </span>
                  {"  "}
                  <span style={{ marginLeft: 8, color: "var(--muted)" }}>score {r.item_score.toFixed(0)}</span>
                </div>
              ))}
            </>
          )}
        </div>

        {result.passed && eligibility && (
          <>
            <div className="section-title">Certificate Eligibility</div>
            <div className="card">
              {eligibility.eligible ? (
                <>
                  <p>You're eligible for a certificate for this course.</p>
                  <div className="action-row">
                    <button className="btn btn-accent" onClick={issueCertificate}>
                      Get Certificate
                    </button>
                  </div>
                </>
              ) : (
                <>
                  <p style={{ marginBottom: 8 }}>Not yet eligible for a certificate:</p>
                  <ul style={{ paddingLeft: 20 }}>
                    {eligibility.missing.map((m, i) => (
                      <li key={i} style={{ marginBottom: 4 }}>{m}</li>
                    ))}
                  </ul>
                </>
              )}
            </div>
          </>
        )}

        {!result.passed && (
          <div className="action-row">
            <button className="btn btn-primary" onClick={startAssessment}>
              Retry Assessment
            </button>
          </div>
        )}
        <div className="action-row">
          <button className="btn btn-outline" onClick={backToList}>
            Back
          </button>
        </div>
      </div>
    );
  }

  // ---------------- Render: active attempt (item capture) ----------------
  if (attempt) {
    const item = attempt.items[currentItemIndex];
    const allCaptured = attempt.items.every((i) => i.completed);
    const overlay = renderOverlay(live);

    return (
      <div className="view">
        <h1 className="page-title">{selected.title}</h1>
        <p className="page-sub">Item {currentItemIndex + 1} of {attempt.items.length}</p>

        <div style={{ display: "flex", gap: 6, marginBottom: 16 }}>
          {attempt.items.map((i, idx) => (
            <span
              key={i.assessment_item_id}
              className="tag"
              style={{
                background: i.completed ? "var(--teal-soft)" : idx === currentItemIndex ? "var(--amber-soft)" : undefined,
                color: i.completed ? "var(--teal)" : idx === currentItemIndex ? "var(--amber)" : undefined,
              }}
            >
              {i.sign}
            </span>
          ))}
        </div>

        <div className="practice-layout">
          <div>
            <div className="expected-panel">
              <div className="expected-eyebrow">Perform this sign</div>
              <div className="expected-sign">{item?.sign ?? "—"}</div>
            </div>
          </div>

          <div>
            <div className="camera-panel">
              <video ref={videoRef} autoPlay playsInline muted />
              <div className={"live-overlay" + (overlay.className ? " " + overlay.className : "")}>{overlay.text}</div>
            </div>
            {captureNote && <div className="live-feedback">{captureNote}</div>}
            <div className="action-row">
              <button className="btn btn-accent" onClick={captureItem} disabled={submittingItem || !item}>
                {submittingItem ? "Analyzing…" : "Capture"}
              </button>
            </div>
          </div>
        </div>

        {allCaptured && (
          <div className="action-row" style={{ marginTop: 20 }}>
            <button className="btn btn-primary" onClick={finalizeAttempt} disabled={finalizing}>
              {finalizing ? "Submitting…" : "Submit Assessment"}
            </button>
          </div>
        )}
      </div>
    );
  }

  // ---------------- Render: instructions ----------------
  return (
    <div className="view">
      <h1 className="page-title">{selected.title}</h1>
      <p className="page-sub">{selected.description}</p>

      <div className="card">
        <div className="section-title" style={{ marginTop: 0 }}>Before you start</div>
        <ul style={{ paddingLeft: 20, lineHeight: 1.9 }}>
          <li>{selected.item_count} sign(s) to perform, presented in a randomized order.</li>
          <li>Passing score: {selected.passing_score} / 100.</li>
          <li>{selected.max_attempts ? `Attempts allowed: ${selected.max_attempts}.` : "No attempt limit."}</li>
          <li>{selected.time_limit_seconds ? `Time limit: ${Math.round(selected.time_limit_seconds / 60)} minute(s), enforced by the server.` : "No time limit."}</li>
          <li>Make sure your camera can clearly see your hand before starting.</li>
        </ul>
      </div>

      {history?.length > 0 && (
        <>
          <div className="section-title">Previous attempts</div>
          <div className="card">
            {history.map((a) => (
              <div className="list-row" key={a.attempt_id}>
                <span>Attempt #{a.attempt_number} — {a.status}</span>
                <span className="tag">{a.score != null ? `${a.score.toFixed(0)}/100` : "—"}</span>
              </div>
            ))}
          </div>
        </>
      )}

      <div className="action-row">
        <button className="btn btn-accent" onClick={startAssessment}>
          Start Assessment
        </button>
        <button className="btn btn-outline" onClick={backToList}>
          Back
        </button>
      </div>
    </div>
  );
}

function renderOverlay(live) {
  if (!live) return { text: "Warming up…", className: "" };
  if (live.frame_status && live.frame_status !== "ok") {
    return { text: CAPTURE_STATE_LABELS[live.frame_status?.toUpperCase()] || live.frame_status, className: "incorrect" };
  }
  if (live.stable_gesture) {
    return { text: `${live.stable_gesture} · stable`, className: "correct" };
  }
  if (live.raw_gesture) {
    return { text: `${live.raw_gesture} · (${live.stability_progress}/${live.stability_required})`, className: "" };
  }
  return { text: "Analyzing…", className: "" };
}