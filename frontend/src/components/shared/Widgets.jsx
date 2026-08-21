export function MetricCard({ label, value, sub }) {
  return (
    <div className="card" style={{ minWidth: 160 }}>
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value === null || value === undefined ? "—" : value}</div>
      {sub && <div style={{ fontSize: 12, color: "var(--muted)", marginTop: 4 }}>{sub}</div>}
    </div>
  );
}

export function MetricRow({ children }) {
  return <div className="action-row" style={{ flexWrap: "wrap", gap: 14 }}>{children}</div>;
}

export function EmptyState({ message }) {
  return (
    <div className="card" style={{ textAlign: "center", color: "var(--muted)", padding: 28 }}>
      {message}
    </div>
  );
}

export function LoadingState({ message = "Loading…" }) {
  return <p className="spinner-row">{message}</p>;
}

export function ErrorState({ error, onRetry }) {
  const status = error?.status;
  let message = error?.message || "Something went wrong.";
  if (status === 401) message = "Your session has expired. Please log in again.";
  else if (status === 403) message = "You don't have access to this.";
  else if (status === 404) message = "Not found.";
  return (
    <div className="card" style={{ textAlign: "center", padding: 28 }}>
      <p style={{ color: "var(--coral)" }}>{message}</p>
      {onRetry && (
        <button className="btn btn-outline" onClick={onRetry} style={{ marginTop: 10 }}>
          Retry
        </button>
      )}
    </div>
  );
}

export function Pagination({ page, pageSize, total, onPageChange }) {
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  if (totalPages <= 1) return null;
  return (
    <div className="action-row" style={{ marginTop: 14 }}>
      <button className="btn btn-outline" disabled={page <= 1} onClick={() => onPageChange(page - 1)}>
        ← Previous
      </button>
      <span style={{ alignSelf: "center", fontSize: 13, color: "var(--muted)" }}>
        Page {page} of {totalPages} ({total} total)
      </span>
      <button className="btn btn-outline" disabled={page >= totalPages} onClick={() => onPageChange(page + 1)}>
        Next →
      </button>
    </div>
  );
}

export function NeedsAttentionBadge({ needsAttention }) {
  if (!needsAttention) return null;
  return <span className="tag" style={{ background: "var(--coral-soft)", color: "var(--coral)" }}>Needs Attention</span>;
}
