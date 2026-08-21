/**
 * AnalyticsCharts.jsx
 * ---------------------
 * Sprint 6 / Phase 29: small, dependency-free SVG charts for the
 * learner dashboard. The project has no charting library installed
 * (checked package.json - only react/react-dom), so per Phase 29's
 * "use the project's existing charting solution if present" (there
 * isn't one) these are plain inline SVG rather than pulling in a new
 * dependency for a handful of simple visuals.
 *
 * Every chart here explicitly handles: no data, exactly one data
 * point, and all-zero values - never crashes or renders a misleading
 * empty/degenerate shape silently.
 */

const BAR_COLOR = "var(--accent, #d7a55a)";
const TRACK_COLOR = "rgba(255,255,255,0.12)";

/** Horizontal 0-100 bar - used for the 5 performance-score components. */
export function ScoreBar({ label, value }) {
  const safe = typeof value === "number" && !Number.isNaN(value) ? Math.min(Math.max(value, 0), 100) : null;
  return (
    <div style={{ marginBottom: 10 }}>
      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 13, marginBottom: 4 }}>
        <span>{label}</span>
        <span>{safe === null ? "—" : `${safe.toFixed(0)}`}</span>
      </div>
      <div style={{ height: 8, borderRadius: 4, background: TRACK_COLOR, overflow: "hidden" }}>
        <div
          style={{
            height: "100%", width: `${safe ?? 0}%`, background: BAR_COLOR, borderRadius: 4,
            transition: "width 0.3s ease",
          }}
        />
      </div>
    </div>
  );
}

/**
 * Simple sparkline-style line chart for a small series of {label, value}
 * points (e.g. per-sign accuracy, or early/recent trend points).
 * Handles 0 points (renders a placeholder message) and 1 point
 * (renders a single dot rather than a degenerate/invisible line).
 */
export function MiniLineChart({ points, height = 120, width = 320, valueSuffix = "" }) {
  const valid = (points || []).filter((p) => typeof p.value === "number" && !Number.isNaN(p.value));

  if (valid.length === 0) {
    return <div style={{ opacity: 0.6, fontSize: 13, padding: "24px 0", textAlign: "center" }}>Not enough data yet.</div>;
  }

  const max = Math.max(...valid.map((p) => p.value), 1);
  const min = Math.min(...valid.map((p) => p.value), 0);
  const range = max - min || 1;
  const padding = 16;
  const innerW = width - padding * 2;
  const innerH = height - padding * 2;

  const coords = valid.map((p, i) => {
    const x = valid.length === 1 ? width / 2 : padding + (i / (valid.length - 1)) * innerW;
    const y = padding + innerH - ((p.value - min) / range) * innerH;
    return { x, y, ...p };
  });

  const pathD = coords.map((c, i) => `${i === 0 ? "M" : "L"} ${c.x.toFixed(1)} ${c.y.toFixed(1)}`).join(" ");

  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" height={height} role="img" aria-label="trend chart">
      {valid.length > 1 && <path d={pathD} fill="none" stroke={BAR_COLOR} strokeWidth="2" />}
      {coords.map((c, i) => (
        <g key={i}>
          <circle cx={c.x} cy={c.y} r={4} fill={BAR_COLOR} />
          <title>{`${c.label}: ${c.value}${valueSuffix}`}</title>
        </g>
      ))}
    </svg>
  );
}

/** Simple horizontal bar chart for per-sign accuracy (or similar categorical data). */
export function BarList({ items, valueKey = "value", labelKey = "label", suffix = "%" }) {
  if (!items || items.length === 0) {
    return <div style={{ opacity: 0.6, fontSize: 13, padding: "12px 0" }}>No signs to show yet.</div>;
  }
  return (
    <div>
      {items.map((item, i) => (
        <ScoreBar key={i} label={item[labelKey]} value={item[valueKey]} />
      ))}
    </div>
  );
}
