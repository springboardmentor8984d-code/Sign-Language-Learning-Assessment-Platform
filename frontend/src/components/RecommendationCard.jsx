/**
 * RecommendationCard.jsx
 * -------------------------
 * Sprint 6 / Phase 30: one card per recommendation. Buttons route to
 * the ACTUAL lesson/practice flow (via the same goToPractice/goToLesson
 * callbacks Courses.jsx already uses) - not a dead-end link.
 */

const ACTION_LABELS = {
  start_practice: "Start Practice",
  review_lesson: "Review Lesson",
  view_lesson: "View Lesson",
};

const TYPE_LABELS = {
  PRACTICE_WEAK_SIGN: "Practice weak sign",
  REVIEW_CONFUSED_SIGNS: "Review confused signs",
  IMPROVE_STABILITY: "Improve stability",
  REVISIT_LESSON: "Revisit lesson",
  CONTINUE_LEARNING_PATH: "Continue learning",
  MAINTENANCE_PRACTICE: "Maintenance practice",
  TAKE_ASSESSMENT: "Take assessment",
};

export default function RecommendationCard({ rec, onAction }) {
  const title = rec.sign ? `Practice '${rec.sign}'` : TYPE_LABELS[rec.type] || "Recommended";
  const actionLabel = ACTION_LABELS[rec.suggested_action] || "Go";

  return (
    <div className="card" style={{ marginBottom: 10, display: "flex", justifyContent: "space-between", alignItems: "center", gap: 12 }}>
      <div>
        <div style={{ fontWeight: 600, marginBottom: 2 }}>{title}</div>
        <div style={{ fontSize: 13, opacity: 0.85, marginBottom: 4 }}>{rec.reason}</div>
        <span className="tag">{TYPE_LABELS[rec.type] || rec.type}</span>
      </div>
      <button className="btn btn-accent" onClick={() => onAction?.(rec)}>
        {actionLabel}
      </button>
    </div>
  );
}
