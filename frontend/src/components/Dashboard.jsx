import { useEffect, useState } from "react";
import { api } from "../api.js";
import { ScoreBar, MiniLineChart, BarList } from "./AnalyticsCharts.jsx";
import RecommendationCard from "./RecommendationCard.jsx";

const FRIENDLY_ERROR_LABELS = {
  THUMB_POSITION: "thumb position",
  INDEX_FINGER: "index finger position",
  MIDDLE_FINGER: "middle finger position",
  RING_FINGER: "ring finger position",
  LITTLE_FINGER: "little finger position",
  HAND_POSITION: "overall hand shape",
  HAND_ORIENTATION: "hand orientation",
  FINGER_SPACING: "finger spacing",
  GESTURE_STABILITY: "gesture stability",
  CAMERA_POSITION: "camera framing",
  CONFIDENCE: "detection confidence",
  GENERAL: "general form",
};

const TREND_LABELS = {
  IMPROVING: "improving",
  STABLE: "holding steady",
  DECLINING: "slipping a bit",
  INSUFFICIENT_DATA: "not enough data yet",
};

/**
 * Dashboard.jsx
 * ---------------
 * Sprint 6 / Phase 28-31: upgraded learner dashboard. Keeps the
 * original Sprint 3 /progress/dashboard call for recent activity (that
 * data + UI already worked well - Phase 0's "don't rewrite working
 * analytics unnecessarily") and adds the new Sprint 6 intelligence
 * (performance score, trend, velocity, error insights, recommendations)
 * alongside it, without turning the page into a wall of numbers: each
 * new section leads with one plain-language sentence before any chart
 * or numbers.
 */
export default function Dashboard({ goToPractice, showToast }) {
  const [legacy, setLegacy] = useState(null);
  const [overview, setOverview] = useState(null);
  const [recommendations, setRecommendations] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([
      api("/progress/dashboard"),
      api("/analytics/me/overview"),
      api("/recommendations/me"),
    ])
      .then(([legacyData, overviewData, recsData]) => {
        setLegacy(legacyData);
        setOverview(overviewData);
        setRecommendations(recsData);
      })
      .catch((e) => setError(e.message));
  }, []);

  function handleRecommendationAction(rec) {
    if (rec.lesson_id != null && goToPractice) {
      goToPractice(rec.lesson_id);
    } else {
      showToast?.("Head to Courses to find this lesson.", "info");
    }
  }

  if (error) {
    return (
      <div className="view">
        <h1 className="page-title">Dashboard</h1>
        <p className="page-sub">Could not load dashboard: {error}</p>
      </div>
    );
  }

  if (!legacy || !overview || !recommendations) {
    return (
      <div className="view">
        <h1 className="page-title">Dashboard</h1>
        <p className="spinner-row">Loading your progress…</p>
      </div>
    );
  }

  const perf = overview.performance_score;
  const isNewLearner = perf.data_quality === "insufficient";

  return (
    <div className="view">
      <h1 className="page-title">Dashboard</h1>
      <p className="page-sub">Your learning overview, updated after every attempt.</p>

      {/* --- Overall performance --- */}
      <div className="section-title">Overall Performance</div>
      <div className="card">
        {isNewLearner ? (
          <p style={{ opacity: 0.85 }}>
            You're just getting started - practice a few signs and your performance score will appear here.
          </p>
        ) : (
          <>
            <div style={{ display: "flex", alignItems: "baseline", gap: 10, marginBottom: 12 }}>
              <div style={{ fontSize: 40, fontWeight: 700 }}>{perf.overall_score.toFixed(0)}</div>
              <div style={{ opacity: 0.7 }}>/ 100</div>
              {perf.data_quality === "partial" && (
                <span className="tag" style={{ marginLeft: 8 }}>still building confidence in this score</span>
              )}
            </div>
            <ScoreBar label="Gesture Accuracy" value={perf.components.gesture_accuracy} />
            <ScoreBar label="Assessment Performance" value={perf.components.assessment_performance} />
            <ScoreBar label="Lesson Completion" value={perf.components.lesson_completion} />
            <ScoreBar label="Practice Consistency" value={perf.components.practice_consistency} />
            <ScoreBar label="Skill Improvement" value={perf.components.skill_improvement_rate} />
          </>
        )}
      </div>

      {/* --- Trend + velocity --- */}
      <div className="grid grid-2">
        <div>
          <div className="section-title">Progress Trend (30 days)</div>
          <div className="card">
            <p style={{ marginBottom: 8 }}>
              Your practice quality is {TREND_LABELS[overview.trend_30d.direction]}.
            </p>
            <MiniLineChart
              points={[
                overview.trend_30d.early_average_score != null && { label: "Earlier", value: overview.trend_30d.early_average_score },
                overview.trend_30d.recent_average_score != null && { label: "Recent", value: overview.trend_30d.recent_average_score },
              ].filter(Boolean)}
            />
          </div>
        </div>
        <div>
          <div className="section-title">Learning Velocity</div>
          <div className="card">
            <p style={{ marginBottom: 8 }}>
              {overview.learning_velocity.lessons_completed_last_7_days} lesson(s) completed and{" "}
              {overview.learning_velocity.signs_reaching_proficiency} sign(s) reached proficiency in the last 7 days.
            </p>
            <div className="list-row">
              <span>Average attempts to proficiency</span>
              <span className="tag">
                {overview.learning_velocity.average_attempts_to_proficiency ?? "—"}
              </span>
            </div>
            <div className="list-row">
              <span>Trend</span>
              <span className="tag">{overview.learning_velocity.velocity_trend}</span>
            </div>
          </div>
        </div>
      </div>

      {/* --- Strong / weak signs --- */}
      <div className="grid grid-2">
        <div>
          <div className="section-title">Strong signs</div>
          <div className="card">
            <BarList
              items={overview.strongest_signs.map((s) => ({ label: s.sign, value: (s.accuracy_rate ?? 0) * 100 }))}
            />
          </div>
        </div>
        <div>
          <div className="section-title">Signs needing practice</div>
          <div className="card">
            <BarList
              items={overview.weakest_signs.map((s) => ({ label: s.sign, value: (s.accuracy_rate ?? 0) * 100 }))}
            />
          </div>
        </div>
      </div>

      {/* --- Error insights (Phase 31: plain language, no raw JSON/DB terms) --- */}
      {overview.top_error_patterns.length > 0 && (
        <>
          <div className="section-title">What to work on</div>
          <div className="card">
            {overview.top_error_patterns.map((p, i) => (
              <div className="list-row" key={i}>
                <span>
                  Most frequent issue: <strong>{FRIENDLY_ERROR_LABELS[p.error_type] || p.error_type.toLowerCase()}</strong>{" "}
                  ({p.affected_signs.join(", ")})
                </span>
                <span className="tag">{p.count}x</span>
              </div>
            ))}
          </div>
        </>
      )}

      {/* --- Recommendations (Phase 30) --- */}
      <div className="section-title">Recommended Practice</div>
      {recommendations.cold_start && (
        <p style={{ opacity: 0.75, marginTop: -6, marginBottom: 10 }}>
          Since you're just starting out, here's where to begin in your learning path.
        </p>
      )}
      {recommendations.recommendations.map((rec, i) => (
        <RecommendationCard key={i} rec={rec} onAction={handleRecommendationAction} />
      ))}

      {/* --- Recent activity (unchanged from Sprint 3/4) --- */}
      <div className="section-title">Recent activity</div>
      <div className="card">
        {legacy.recent_practice_history.length === 0 ? (
          <div className="list-row">Nothing yet</div>
        ) : (
          legacy.recent_practice_history.map((r, i) => (
            <div className="list-row" key={i}>
              <span>
                {r.expected_sign} → {r.predicted_sign}
              </span>
              <span className={"tag" + (r.correct ? " correct" : " incorrect")}>
                {r.correct ? "correct" : "missed"}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
