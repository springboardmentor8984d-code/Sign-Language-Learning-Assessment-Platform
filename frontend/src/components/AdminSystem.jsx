import { useEffect, useState } from "react";
import { api } from "../api.js";
import { MetricCard, MetricRow, LoadingState, ErrorState } from "./shared/Widgets.jsx";

export default function AdminSystem() {
  const [status, setStatus] = useState(null);
  const [error, setError] = useState(null);

  function load() {
    setError(null);
    api("/admin/system/status").then(setStatus).catch(setError);
  }

  useEffect(load, []);

  if (error) return <ErrorState error={error} onRetry={load} />;
  if (!status) return <LoadingState />;

  return (
    <div>
      <MetricRow>
        <MetricCard label="API" value={status.api_status} />
        <MetricCard label="Database" value={status.database} />
        <MetricCard label="AI Engine" value={status.ai_engine_loaded ? "Loaded" : "Unavailable"} />
        <MetricCard label="Model Version" value={status.model_version} />
        <MetricCard label="Assessment Engine" value={status.assessment_engine_version} />
        <MetricCard label="Reference Profiles" value={status.reference_profile_version} />
      </MetricRow>
    </div>
  );
}
