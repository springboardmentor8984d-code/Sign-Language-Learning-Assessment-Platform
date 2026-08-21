import { useEffect, useState } from "react";
import { api } from "../api.js";
import { LoadingState, ErrorState, EmptyState, Pagination } from "./shared/Widgets.jsx";

export default function AdminAuditLog() {
  const [data, setData] = useState(null);
  const [page, setPage] = useState(1);
  const [error, setError] = useState(null);

  function load(p = page) {
    setError(null);
    api(`/admin/audit-log?page=${p}&page_size=20`)
      .then((res) => { setData(res); setPage(res.page); })
      .catch(setError);
  }

  useEffect(() => load(1), []);

  if (error) return <ErrorState error={error} onRetry={() => load(1)} />;
  if (!data) return <LoadingState />;

  return (
    <div>
      <p className="page-sub">Administrative actions are permanently recorded and cannot be edited or deleted.</p>
      {data.entries.length === 0 ? (
        <EmptyState message="No recent activity." />
      ) : (
        <>
          <div className="card">
            {data.entries.map((e) => (
              <div key={e.id} className="list-row">
                <span>
                  <strong>{e.action}</strong> — {e.resource_type}
                  {e.resource_id ? ` (${e.resource_id})` : ""} by {e.actor_name || "unknown"}
                </span>
                <span className="mono" style={{ fontSize: 12, color: "var(--muted)" }}>
                  {new Date(e.created_at).toLocaleString()}
                </span>
              </div>
            ))}
          </div>
          <Pagination page={data.page} pageSize={data.page_size} total={data.total} onPageChange={load} />
        </>
      )}
    </div>
  );
}
