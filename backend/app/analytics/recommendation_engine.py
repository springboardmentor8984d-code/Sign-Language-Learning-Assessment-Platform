"""
recommendation_engine.py
---------------------------
Sprint 6 / Phases 16-20: explainable, rule/statistical (NOT ML)
personalized practice recommendations. Every candidate is generated
from real persisted attempts/progress - nothing random, nothing
fabricated (Sprint 6's Critical Rule). Full documentation of every
factor and weight lives in docs/recommendation_engine.md.

Public entry point: `build_recommendations(...)`. Everything else here
is a private candidate generator for one recommendation TYPE, kept
separate so each type's logic is independently readable and testable.
"""

from collections import defaultdict
from datetime import datetime, timezone

from app.analytics import constants as C
from app.analytics.confusion import confusion_count_for_sign
from app.analytics.sign_metrics import meaningful_attempts

UNSTABLE_FRACTION_THRESHOLD = 0.30  # HEURISTIC: >= this fraction of a sign's attempts being UNSTABLE triggers IMPROVE_STABILITY
QUALITY_DECLINE_THRESHOLD = -10.0    # HEURISTIC: recent-vs-early gesture_quality delta this low triggers REVISIT_LESSON


def _is_practiceable(lesson) -> bool:
    """Phase 16's hard rule: never recommend AI practice for a sign the
    platform can't currently AI-assess (dynamic signs, or a static sign
    with no model support / practice disabled)."""
    return (
        lesson is not None
        and lesson.recognition_mode.value == "static"
        and lesson.practice_enabled
        and lesson.recognition_available
    )


def _clamp01(x: float) -> float:
    return min(max(x, 0.0), 1.0)


def _priority(*, weakness=0.0, confusion=0.0, recency=0.0, learning_path=0.0, practice_deficit=0.0) -> float:
    w = C.RECOMMENDATION_WEIGHTS
    score = (
        w["weakness"] * _clamp01(weakness) + w["confusion"] * _clamp01(confusion)
        + w["recency"] * _clamp01(recency) + w["learning_path"] * _clamp01(learning_path)
        + w["practice_deficit"] * _clamp01(practice_deficit)
    )
    return round(_clamp01(score), 4)


def _recency_factor(last_practiced_at: datetime | None, now: datetime) -> float:
    if last_practiced_at is None:
        return 1.0
    days = (now - last_practiced_at).days
    return _clamp01(days / C.RECOMMENDATION_RECENCY_CAP_DAYS)


def _weak_sign_candidates(sign_metrics: dict, lessons_by_sign: dict, confusion_pairs: list, now: datetime) -> list[dict]:
    candidates = []
    for sign, m in sign_metrics.items():
        if m["state"] not in ("WEAK", "DEVELOPING"):
            continue
        lesson = lessons_by_sign.get(sign)
        if not _is_practiceable(lesson):
            continue

        recent_acc = m.get(f"recent_{C.RECENT_WINDOW_SMALL}_accuracy") or m["accuracy_rate"] or 0.0
        weakness = 1.0 - recent_acc
        conf_count = confusion_count_for_sign(confusion_pairs, sign)
        confusion_factor = _clamp01(conf_count / 5.0)  # HEURISTIC normalization: 5+ confusions = max factor
        recency = _recency_factor(
            datetime.fromisoformat(m["last_practiced_at"]) if m["last_practiced_at"] else None, now
        )

        priority = _priority(weakness=weakness, confusion=confusion_factor, recency=recency)
        candidates.append({
            "type": "PRACTICE_WEAK_SIGN", "sign": sign, "lesson_id": lesson.id if lesson else None,
            "priority": priority,
            "reason": f"Your recent accuracy for '{sign}' is {recent_acc:.0%}"
                      + (f", and it's been confused with another sign {conf_count} times." if conf_count else "."),
            "supporting_metrics": {"recent_accuracy": recent_acc, "attempts": m["attempts"], "confusion_count": conf_count},
            "suggested_action": "start_practice", "basis": "performance",
        })
    return candidates


def _confusion_candidates(sign_metrics: dict, lessons_by_sign: dict, confusion_pairs: list) -> list[dict]:
    candidates = []
    seen_signs = set()
    for pair in confusion_pairs:
        expected = pair["expected"]
        if expected in seen_signs:
            continue
        lesson = lessons_by_sign.get(expected)
        if not _is_practiceable(lesson):
            continue
        seen_signs.add(expected)

        m = sign_metrics.get(expected, {})
        max_count = confusion_pairs[0]["count"] if confusion_pairs else 1
        confusion_factor = _clamp01(pair["count"] / max_count)
        weakness = 1.0 - (m.get(f"recent_{C.RECENT_WINDOW_SMALL}_accuracy") or m.get("accuracy_rate") or 0.5)

        priority = _priority(weakness=weakness * 0.5, confusion=confusion_factor)
        candidates.append({
            "type": "REVIEW_CONFUSED_SIGNS", "sign": expected, "lesson_id": lesson.id if lesson else None,
            "priority": priority,
            "reason": f"You've signed '{pair['predicted']}' instead of '{expected}' {pair['count']} time(s) recently.",
            "supporting_metrics": {"confused_with": pair["predicted"], "count": pair["count"]},
            "suggested_action": "start_practice", "basis": "performance",
        })
    return candidates


def _stability_candidates(attempts: list, lessons_by_sign: dict) -> list[dict]:
    by_sign = defaultdict(list)
    for a in attempts:
        by_sign[a.expected_gesture].append(a)

    candidates = []
    for sign, sign_attempts in by_sign.items():
        if len(sign_attempts) < C.MIN_ATTEMPTS_FOR_RELIABLE_STATE:
            continue
        lesson = lessons_by_sign.get(sign)
        if not _is_practiceable(lesson):
            continue
        unstable_count = sum(1 for a in sign_attempts if a.assessment_state == "UNSTABLE")
        fraction = unstable_count / len(sign_attempts)
        if fraction < UNSTABLE_FRACTION_THRESHOLD:
            continue

        priority = _priority(weakness=fraction)
        candidates.append({
            "type": "IMPROVE_STABILITY", "sign": sign, "lesson_id": lesson.id,
            "priority": priority,
            "reason": f"{unstable_count} of your last {len(sign_attempts)} attempts at '{sign}' were flagged unstable - "
                      "try holding the gesture steadier before submitting.",
            "supporting_metrics": {"unstable_fraction": round(fraction, 2), "attempts": len(sign_attempts)},
            "suggested_action": "start_practice", "basis": "performance",
        })
    return candidates


def _revisit_lesson_candidates(attempts: list, lessons_by_sign: dict) -> list[dict]:
    from app.analytics.improvement import _split  # reuse the same overlap-safe window split used by compute_improvement

    by_sign = defaultdict(list)
    for a in meaningful_attempts(attempts):
        by_sign[a.expected_gesture].append(a)

    candidates = []
    for sign, sign_attempts in by_sign.items():
        chronological = sorted(sign_attempts, key=lambda a: a.created_at)
        if len(chronological) < C.IMPROVEMENT_MIN_TOTAL_ATTEMPTS:
            continue
        lesson = lessons_by_sign.get(sign)
        if not _is_practiceable(lesson):
            continue

        early, recent = _split(chronological)
        early_q = [a.gesture_quality_score for a in early if a.gesture_quality_score is not None]
        recent_q = [a.gesture_quality_score for a in recent if a.gesture_quality_score is not None]
        if not early_q or not recent_q:
            continue
        delta = (sum(recent_q) / len(recent_q)) - (sum(early_q) / len(early_q))
        if delta > QUALITY_DECLINE_THRESHOLD:
            continue

        priority = _priority(weakness=_clamp01(-delta / 30.0))
        candidates.append({
            "type": "REVISIT_LESSON", "sign": sign, "lesson_id": lesson.id,
            "priority": priority,
            "reason": f"Gesture quality for '{sign}' has declined by {abs(round(delta, 1))} points recently.",
            "supporting_metrics": {"quality_delta": round(delta, 1)},
            "suggested_action": "review_lesson", "basis": "performance",
        })
    return candidates


def _maintenance_candidates(sign_mastery: dict, lessons_by_sign: dict, now: datetime) -> list[dict]:
    candidates = []
    for sign, mastery in sign_mastery.items():
        if mastery["mastery_state"] not in ("MASTERED", "PROFICIENT"):
            continue
        lesson = lessons_by_sign.get(sign)
        if not _is_practiceable(lesson):
            continue
        days_since = mastery.get("days_since_practice")
        if days_since is None or days_since < C.REVIEW_INTERVAL_DAYS.get(mastery["mastery_state"], 14):
            continue  # not due for review yet

        # Maintenance is a low-urgency reminder, not a weakness signal -
        # priority grows slowly and caps well below a real weak-sign
        # recommendation's typical priority.
        priority = round(min(0.3 + days_since / 300.0, 0.55), 4)
        candidates.append({
            "type": "MAINTENANCE_PRACTICE", "sign": sign, "lesson_id": lesson.id,
            "priority": priority,
            "reason": f"'{sign}' was mastered but hasn't been practiced in {days_since} days - a quick refresh keeps it sharp.",
            "supporting_metrics": {"days_since_practice": days_since, "mastery_state": mastery["mastery_state"]},
            "suggested_action": "start_practice", "basis": "performance",
        })
    return candidates


def _learning_path_candidates(course_progress: dict, lessons_by_id: dict, *, limit: int = 5) -> list[dict]:
    candidates = []
    for entry in course_progress.get("lessons", []):
        if entry["status"] != "not_started":
            continue
        lesson = lessons_by_id.get(entry["lesson_id"])
        candidates.append({
            "type": "CONTINUE_LEARNING_PATH", "sign": lesson.sign if lesson else None,
            "lesson_id": entry["lesson_id"],
            "priority": round(0.5 - 0.01 * len(candidates), 4),  # earlier-in-order lessons rank slightly higher
            "reason": "Next lesson in your learning path.",
            "supporting_metrics": {}, "suggested_action": "view_lesson", "basis": "learning_path",
        })
        if len(candidates) >= limit:
            break
    return candidates


def _take_assessment_candidates(lesson_progress_rows: list, attempts: list, lessons_by_id: dict, *, limit: int = 2) -> list[dict]:
    """Phase 17's TAKE_ASSESSMENT type: a lesson the learner has VIEWED
    (real engagement) but never actually attempted (0 real assessment
    rows) - a concrete, evidenced gap between reading content and
    practicing it, not a guess."""
    attempted_lesson_ids = {a.lesson_id for a in attempts}
    candidates = []
    for row in lesson_progress_rows:
        if row.viewed_at is None or row.lesson_id in attempted_lesson_ids:
            continue
        lesson = lessons_by_id.get(row.lesson_id)
        if not _is_practiceable(lesson):
            continue
        candidates.append({
            "type": "TAKE_ASSESSMENT", "sign": lesson.sign, "lesson_id": lesson.id,
            "priority": 0.4,
            "reason": f"You've viewed the lesson for '{lesson.sign}' but haven't practiced it yet.",
            "supporting_metrics": {}, "suggested_action": "start_practice", "basis": "performance",
        })
        if len(candidates) >= limit:
            break
    return candidates


def _diversify(candidates: list[dict]) -> list[dict]:
    """Phase 19: sort by priority, then greedily select enforcing at
    most RECOMMENDATION_MAX_PER_TYPE per type and exactly one
    recommendation per sign, until RECOMMENDATION_TARGET_COUNT is
    reached or candidates run out."""
    candidates = sorted(candidates, key=lambda c: c["priority"], reverse=True)
    selected = []
    per_type_count = defaultdict(int)
    seen_signs = set()

    for c in candidates:
        if len(selected) >= C.RECOMMENDATION_TARGET_COUNT:
            break
        if c["sign"] is not None and c["sign"] in seen_signs:
            continue
        if per_type_count[c["type"]] >= C.RECOMMENDATION_MAX_PER_TYPE:
            continue
        selected.append(c)
        per_type_count[c["type"]] += 1
        if c["sign"] is not None:
            seen_signs.add(c["sign"])

    return selected


def build_recommendations(
    *, attempts: list, sign_metrics: dict, sign_mastery: dict, confusion_pairs: list,
    lessons_by_sign: dict, lessons_by_id: dict, lesson_progress_rows: list,
    primary_course_progress: dict, now: datetime | None = None,
) -> dict:
    """
    Returns {"recommendations": [...], "cold_start": bool, "recommendation_engine_version": "..."}.

    Phase 20 cold start: fewer than COLD_START_MIN_MEANINGFUL_ATTEMPTS
    total meaningful attempts -> ONLY learning-path-based candidates are
    generated (no performance claims are made about a learner with
    essentially no history).
    """
    now = now or datetime.now(timezone.utc)
    total_meaningful = len(meaningful_attempts(attempts))
    cold_start = total_meaningful < C.COLD_START_MIN_MEANINGFUL_ATTEMPTS

    if cold_start:
        candidates = _learning_path_candidates(primary_course_progress, lessons_by_id, limit=C.RECOMMENDATION_TARGET_COUNT)
        # Phase 19/20: cold start is ALL one type by design (learning-path),
        # so the per-type diversity cap in _diversify() (meant to keep a
        # mixed set of performance-based types from over-recommending one
        # type) doesn't apply here - just take them in course order.
        selected = candidates[:C.RECOMMENDATION_TARGET_COUNT]
        return {
            "recommendations": selected, "cold_start": cold_start,
            "recommendation_engine_version": C.RECOMMENDATION_ENGINE_VERSION,
        }

    candidates = []
    candidates += _weak_sign_candidates(sign_metrics, lessons_by_sign, confusion_pairs, now)
    candidates += _confusion_candidates(sign_metrics, lessons_by_sign, confusion_pairs)
    candidates += _stability_candidates(attempts, lessons_by_sign)
    candidates += _revisit_lesson_candidates(attempts, lessons_by_sign)
    candidates += _maintenance_candidates(sign_mastery, lessons_by_sign, now)
    candidates += _learning_path_candidates(primary_course_progress, lessons_by_id, limit=2)
    candidates += _take_assessment_candidates(lesson_progress_rows, attempts, lessons_by_id, limit=1)

    selected = _diversify(candidates)

    # Phase 19: guarantee at least RECOMMENDATION_MIN_COUNT if learning-path
    # candidates can fill the gap (never fabricate a performance claim to
    # hit the minimum - only ever backfill with path-based ones).
    if len(selected) < C.RECOMMENDATION_MIN_COUNT:
        selected_signs = {c["sign"] for c in selected if c["sign"] is not None}
        for c in _learning_path_candidates(primary_course_progress, lessons_by_id, limit=C.RECOMMENDATION_TARGET_COUNT):
            if len(selected) >= C.RECOMMENDATION_MIN_COUNT:
                break
            if c["sign"] in selected_signs:
                continue
            selected.append(c)
            if c["sign"] is not None:
                selected_signs.add(c["sign"])

    return {
        "recommendations": selected, "cold_start": cold_start,
        "recommendation_engine_version": C.RECOMMENDATION_ENGINE_VERSION,
    }
