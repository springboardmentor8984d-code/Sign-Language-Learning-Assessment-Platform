import { useEffect, useState } from "react";

/**
 * CertificateVerify.jsx
 * -------------------------
 * Sprint 8 / Phase 27-29, 32: the PUBLIC certificate verification page
 * - reached via a certificate PDF's QR code or the printed
 * /verify-certificate/{code} URL. Deliberately rendered OUTSIDE the
 * normal authenticated app shell (no Sidebar, no useAuth()) - see
 * App.jsx, which checks window.location.pathname for this route
 * before anything auth-related runs, since anyone (including someone
 * not logged in, or not a SignPath user at all - e.g. an employer
 * checking a candidate's certificate) must be able to load this page.
 *
 * Calls GET /certificates/verify/{code} directly with plain `fetch`
 * (not api.js's `api()`), since that endpoint takes no Authorization
 * header at all and api.js's 401-retry/refresh logic doesn't apply
 * here - this page has no session to refresh.
 *
 * Visual design mirrors the PDF certificate (navy header band, cream
 * card, gold accents, diamond dividers) so a verifier lands on
 * something visually consistent with the certificate they just
 * scanned. Nothing about the fetch/data logic below changed.
 */
export default function CertificateVerify({ code }) {
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    const base = import.meta.env.VITE_API_BASE_URL || "";
    fetch(`${base}/certificates/verify/${encodeURIComponent(code)}`)
      .then((res) => {
        if (!res.ok) throw new Error("Verification service unavailable.");
        return res.json();
      })
      .then(setResult)
      .catch((e) => setError(e.message));
  }, [code]);

  return (
    <div
      style={{
        minHeight: "100vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        background: "var(--ink)",
        padding: 20,
      }}
    >
      <div
        style={{
          width: "100%",
          maxWidth: 460,
          background: "var(--parchment)",
          borderRadius: 16,
          overflow: "hidden",
          boxShadow: "0 20px 60px rgba(0, 0, 0, 0.35)",
          border: "1px solid rgba(232, 163, 61, 0.35)",
        }}
      >
        {/* navy header band, echoing the PDF's header */}
        <div style={{ background: "var(--ink)", padding: "26px 30px 20px", textAlign: "center" }}>
          <div style={{ display: "flex", alignItems: "baseline", justifyContent: "center", gap: 8 }}>
            <span style={{ color: "var(--amber)", fontSize: 20 }}>◈</span>
            <span style={{ fontFamily: "var(--display)", fontWeight: 600, fontSize: 22, color: "var(--parchment)" }}>
              SignPath
            </span>
          </div>
          <div style={{ fontSize: 10.5, letterSpacing: "0.12em", color: "var(--muted-on-dark)", marginTop: 6 }}>
            SIGN LANGUAGE LEARNING &amp; ASSESSMENT
          </div>
        </div>
        <div style={{ height: 3, background: "var(--amber)" }} />

        <div style={{ padding: "26px 30px 30px" }}>
          <div
            style={{
              textAlign: "center",
              fontSize: 11.5,
              letterSpacing: "0.1em",
              color: "var(--muted)",
              fontWeight: 600,
              marginBottom: 4,
            }}
          >
            CERTIFICATE VERIFICATION
          </div>
          <Divider />

          {error && <div className="auth-error" style={{ marginTop: 18 }}>{error}</div>}

          {!error && !result && (
            <p className="spinner-row" style={{ justifyContent: "center", marginTop: 22 }}>
              Checking certificate…
            </p>
          )}

          {result && (
            <div style={{ marginTop: 18 }}>
              {result.valid ? (
                <>
                  <StatusBadge tone="teal" label="Valid Certificate" />
                  <VerifiedDetails result={result} />
                </>
              ) : (
                <>
                  <StatusBadge
                    tone="coral"
                    label={result.status === "REVOKED" ? "Certificate Revoked" : "Not a Valid Certificate"}
                  />
                  {result.status && <VerifiedDetails result={result} />}
                </>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function Divider() {
  return (
    <div style={{ display: "flex", alignItems: "center", gap: 8, margin: "10px 0 0" }}>
      <div style={{ flex: 1, height: 1, background: "var(--line)" }} />
      <div style={{ width: 6, height: 6, background: "var(--amber)", transform: "rotate(45deg)" }} />
      <div style={{ flex: 1, height: 1, background: "var(--line)" }} />
    </div>
  );
}

function StatusBadge({ tone, label }) {
  const color = tone === "teal" ? "var(--teal)" : "var(--coral)";
  const soft = tone === "teal" ? "var(--teal-soft)" : "var(--coral-soft)";
  return (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 10 }}>
      <div
        style={{
          width: 52,
          height: 52,
          borderRadius: "50%",
          background: soft,
          border: `1.5px solid ${color}`,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          fontSize: 24,
          color,
        }}
      >
        {tone === "teal" ? "✓" : "✗"}
      </div>
      <div style={{ fontFamily: "var(--display)", fontWeight: 600, fontSize: 17, color: "var(--ink-text)" }}>
        {label}
      </div>
    </div>
  );
}

function VerifiedDetails({ result }) {
  const rows = [
    { label: "Certificate No.", value: result.certificate_number },
    { label: "Issued", value: new Date(result.issued_at).toLocaleDateString() },
  ];
  if (result.performance_score != null) {
    rows.push({ label: "Performance Score", value: `${result.performance_score.toFixed(0)} / 100` });
  }

  return (
    <div style={{ marginTop: 20 }}>
      <div style={{ textAlign: "center" }}>
        <div style={{ fontFamily: "var(--display)", fontWeight: 700, fontSize: 22, color: "var(--ink-text)" }}>
          {result.learner_name}
        </div>
        <div style={{ fontSize: 13.5, color: "var(--muted)", marginTop: 3 }}>{result.course_title}</div>
      </div>

      <div style={{ height: 1, background: "var(--line)", margin: "18px 0 14px" }} />

      <div style={{ display: "flex", flexDirection: "column", gap: 9 }}>
        {rows.map((row) => (
          <div key={row.label} style={{ display: "flex", justifyContent: "space-between", fontSize: 13.5 }}>
            <span
              style={{
                color: "var(--amber)",
                fontWeight: 600,
                fontSize: 11,
                letterSpacing: "0.06em",
                textTransform: "uppercase",
              }}
            >
              {row.label}
            </span>
            <span className="mono" style={{ color: "var(--ink-text)" }}>{row.value}</span>
          </div>
        ))}
      </div>
    </div>
  );
}