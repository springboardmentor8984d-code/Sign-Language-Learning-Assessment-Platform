from datetime import datetime, timedelta, date as date_cls
from typing import List, Dict, Any
from sqlalchemy.sql import text
from sqlalchemy.orm import Session

def _parse_date(val: Any) -> Any:
    if isinstance(val, date_cls):
        return val
    if isinstance(val, datetime):
        return val.date()
    if isinstance(val, str):
        try:
            return datetime.strptime(val.split()[0].split("T")[0], "%Y-%m-%d").date()
        except Exception:
            pass
    return None

def get_streak_metrics(user_id: int, db: Session) -> Dict[str, Any]:
    """Calculates active daily streak count, historic longest streak, and last practice date."""
    query = text("""
        SELECT DISTINCT DATE(timestamp) as practice_date
        FROM attempt_logs
        WHERE user_id = :uid
        ORDER BY practice_date DESC
    """)
    result = db.execute(query, {"uid": user_id}).fetchall()
    
    parsed_dates = []
    for row in result:
        parsed = _parse_date(row.practice_date)
        if parsed and parsed not in parsed_dates:
            parsed_dates.append(parsed)
            
    dates = sorted(parsed_dates, reverse=True)
    
    if not dates:
        return {"current_streak": 0, "longest_streak": 0, "last_practiced": None}
        
    today = datetime.utcnow().date()
    yesterday = today - timedelta(days=1)
    
    # Check current active streak
    if dates[0] not in (today, yesterday):
        current_streak = 0
    else:
        current_streak = 1
        for i in range(len(dates) - 1):
            if (dates[i] - dates[i+1]).days == 1:
                current_streak += 1
            elif (dates[i] - dates[i+1]).days > 1:
                break
                
    # Calculate historic longest streak
    longest_streak = 0
    temp_streak = 1
    for i in range(1, len(dates)):
        if (dates[i-1] - dates[i]).days == 1:
            temp_streak += 1
        elif (dates[i-1] - dates[i]).days > 1:
            longest_streak = max(longest_streak, temp_streak)
            temp_streak = 1
    longest_streak = max(longest_streak, temp_streak)
    
    return {
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "last_practiced": dates[0].isoformat()
    }


def generate_recommendations(user_id: int, db: Session) -> List[Dict[str, Any]]:
    """Gathers weak performance areas and streak details to generate personalized task recommendations."""
    recommendations = []
    
    # 1. Streak Evaluation
    streak_data = get_streak_metrics(user_id, db)
    today_str = datetime.utcnow().date().isoformat()
    
    if streak_data["current_streak"] > 0 and streak_data["last_practiced"] != today_str:
        recommendations.append({
            "id": "streak-review",
            "type": "STREAK_PRESERVATION",
            "title": "Keep your streak alive!",
            "description": f"Complete a quick practice session to extend your {streak_data['current_streak']}-day practice streak.",
            "action_url": "/sandbox",
            "priority": 1
        })
        
    # 2. Weak Areas Discovery using SQL CTE Query
    weak_query = text("""
        WITH user_attempts AS (
            SELECT 
                sign_id, 
                score,
                ROW_NUMBER() OVER (PARTITION BY sign_id ORDER BY timestamp DESC) as rn
            FROM attempt_logs
            WHERE user_id = :uid
        )
        SELECT 
            sign_id, 
            AVG(score) as average_accuracy
        FROM user_attempts
        WHERE rn <= 5
        GROUP BY sign_id
        HAVING AVG(score) < 70.0 AND COUNT(score) >= 3
    """)
    weak_signs = db.execute(weak_query, {"uid": user_id}).fetchall()
    
    for weak in weak_signs:
        sign_name = str(weak.sign_id)
        avg_score = int(weak.average_accuracy)
        
        lesson_title = db.execute(
            text("SELECT title FROM lessons WHERE target_sign = :ts"), {"ts": sign_name}
        ).scalar()
        
        target_name = lesson_title if lesson_title else f"Sign '{sign_name}'"
        
        recommendations.append({
            "id": f"remediation-{sign_name}",
            "type": "REMEDIATION",
            "title": f"Review {target_name}",
            "description": f"Your average accuracy is {avg_score}%. Practice to improve this sign.",
            "action_url": f"/sandbox?sign={sign_name}",
            "priority": 2
        })
        
    # 3. Progression Recommendation
    query = text("""
        SELECT l.id, l.title, c.title as course_title 
        FROM enrollments e
        JOIN courses c ON e.course_id = c.id
        JOIN modules m ON m.course_id = c.id
        JOIN lessons l ON l.module_id = m.id
        WHERE e.user_id = :uid AND e.is_completed = FALSE
        ORDER BY m.order_index ASC, l.order_index ASC
        LIMIT 1
    """)
    next_lesson = db.execute(query, {"uid": user_id}).fetchone()
    if next_lesson:
        recommendations.append({
            "id": f"progression-{next_lesson.id}",
            "type": "PROGRESSION",
            "title": f"Next Up: {next_lesson.title}",
            "description": f"Continue progression in {next_lesson.course_title}.",
            "action_url": f"/sandbox?lesson={next_lesson.id}",
            "priority": 3
        })
    else:
        recommendations.append({
            "id": "progression-default",
            "type": "PROGRESSION",
            "title": "Start Practice: Letter A",
            "description": "Begin with foundational ASL finger spelling practice.",
            "action_url": "/sandbox?sign=A",
            "priority": 3
        })
        
    # Sort recommendations by priority and return top 3
    recommendations.sort(key=lambda x: x.get("priority", 99))
    return recommendations[:3]
