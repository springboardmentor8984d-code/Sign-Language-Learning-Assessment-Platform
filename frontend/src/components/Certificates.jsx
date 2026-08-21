import { useEffect, useState } from "react";
import { api, apiBlob } from "../api.js";
import { EmptyState, ErrorState, LoadingState } from "./shared/Widgets.jsx";

/**
 * Certificates.jsx
 * -------------------
 * Sprint 8 / Phase 36: "My Certificates" - the learner's own issued
 * certificates. Downloads go through `apiBlob()` (bearer-token
 * authenticated, since certificate PDFs are private per-Phase 31 - not
 * a plain <a href> like the existing report-file links, which are
 * unauthenticated static files).
 */
export default function Certificates({ showToast }) {
  const [certificates, setCertificates] = useState(null);
  const [error, setError] = useState(null);
  const [downloadingId, setDownloadingId] = useState(null);

  function load() {
    setError(null);
    api("/certificates/me").then((r) => setCertificates(r.certificates)).catch(setError);
  }

  useEffect(load, []);

  async function download(cert) {
    setDownloadingId(cert.id);
    try {
      const blob = await apiBlob(`/certificates/${cert.id}/download`);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${cert.certificate_number}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (e) {
      showToast?.("Could not download certificate: " + e.message, true);
    } finally {
      setDownloadingId(null);
    }
  }

  function copyVerifyLink(cert) {
    // The verification code itself isn't returned by /certificates/me
    // (only safe summary fields) - verification is reached via the
    // downloaded PDF's QR code / printed URL, consistent with the
    // certificate being the source of truth for its own verification
    // link rather than duplicating the code in this list view.
    showToast?.("Open the downloaded PDF for this certificate's verification link and QR code.");
  }

  if (error) return <ErrorState error={error} onRetry={load} />;
  if (!certificates) return <LoadingState />;

  return (
    <div className="view">
      <h1 className="page-title">My Certificates</h1>
      <p className="page-sub">Certificates you've earned by passing a course's final assessment.</p>

      {certificates.length === 0 ? (
        <EmptyState message="No certificates yet — pass a course's final assessment to earn one." />
      ) : (
        certificates.map((cert) => (
          <div className="card lesson-card" key={cert.id}>
            <div>
              <strong>{cert.course_title}</strong>
              <div className="lesson-desc">
                {cert.certificate_number} · Issued {new Date(cert.issued_at).toLocaleDateString()}
                {cert.performance_score != null && ` · Score ${cert.performance_score.toFixed(0)}/100`}
              </div>
              {cert.status === "REVOKED" && (
                <div style={{ marginTop: 4, fontSize: 12.5, color: "var(--coral)" }}>
                  Revoked{cert.revocation_reason ? `: ${cert.revocation_reason}` : ""}
                </div>
              )}
            </div>
            <div style={{ display: "flex", gap: 10, alignItems: "center" }}>
              <span className={"tag" + (cert.status === "ACTIVE" ? " correct" : " incorrect")}>{cert.status}</span>
              <button className="btn btn-outline" onClick={() => copyVerifyLink(cert)}>
                Verify
              </button>
              <button className="btn btn-primary" onClick={() => download(cert)} disabled={downloadingId === cert.id}>
                {downloadingId === cert.id ? "Downloading…" : "Download PDF"}
              </button>
            </div>
          </div>
        ))
      )}
    </div>
  );
}
